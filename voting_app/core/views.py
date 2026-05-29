from django.shortcuts import render, redirect
from django.contrib import messages
from django.conf import settings
from bson import ObjectId
import datetime
import random
from django.contrib.messages import get_messages
import logging

# Connexion MongoDB
db = settings.MONGO_DB

# ========================= HOME ==============================
def home(request):
    return redirect("/login/")


# ========================= AUTH ==============================

def clear_messages(request):
    storage = get_messages(request)
    for _ in storage:
        pass

def register(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")
        role = request.POST.get("role", "UTILISATEUR")

        if db.utilisateurs.find_one({"username": username}):
            messages.error(request, "Ce nom d'utilisateur existe déjà.")
            return render(request, "register.html")

        if role not in ["UTILISATEUR", "ADMIN"]:
            role = "UTILISATEUR"

        db.utilisateurs.insert_one({
            "username": username,
            "password": password,
            "role": role,
            "email": username + "@example.com",
            "date_creation": datetime.datetime.utcnow(),
        })

        messages.success(request, "Compte créé avec succès !")
        return redirect("/login/")

    return render(request, "register.html")


def login(request):
    clear_messages(request)

    if request.method == "POST":
        identifier = (request.POST.get("identifier") or "").strip()
        password = request.POST.get("password") or ""

        # Find user by username OR email first
        user = db.utilisateurs.find_one({"$or": [{"username": identifier}, {"email": identifier}]})

        if not user:
            messages.error(request, "Aucun utilisateur trouvé pour cet identifiant.")
            return render(request, "login.html")

        # Verify password
        if user.get("password") != password:
            messages.error(request, "Mot de passe incorrect.")
            return render(request, "login.html")

        # Successful login
        request.session["user"] = user.get("username")
        request.session["role"] = user.get("role", "UTILISATEUR")
        messages.success(request, "Connexion réussie !")

        # Redirection selon le rôle
        if user.get("role") == "ADMIN":
            return redirect("/admin/polls/")
        else:
            return redirect("/dashboard/")

    return render(request, "login.html")


def logout(request):
    request.session.flush()
    return redirect("/login/")


# ========================= DASHBOARD ==============================

def dashboard(request):
    polls = list(db.sondages.find({}))
    for p in polls:
        p["id"] = str(p["_id"])
        del p["_id"]
    return render(request, "dashboard.html", {"polls": polls})


# ========================= PUBLIC LIST ==============================

def list_polls(request):
    polls = list(db.sondages.find({}))
    for poll in polls:
        poll["id"] = str(poll["_id"])
        del poll["_id"]
    return render(request, "polls_list.html", {"polls": polls})


# =========================  DETAIL + VOTE ==============================

def poll_detail(request, poll_id):
    poll = db.sondages.find_one({"_id": ObjectId(poll_id)})
    if not poll:
        messages.error(request, "Sondage introuvable.")
        return redirect("/polls/")

    options = list(db.options.find({"sondage_id": ObjectId(poll_id)}))
    for opt in options:
        opt["id"] = str(opt["_id"])
        del opt["_id"]

    if request.method == "POST":
        option_id = request.POST.get("option")
        if not option_id:
            messages.error(request, "Veuillez sélectionner une option.")
            return redirect(request.path)

        db.votes.insert_one({
            "utilisateur_id": request.session.get("user", "anonyme"),
            "sondage_id": ObjectId(poll_id),
            "option_id": ObjectId(option_id),
            "date_vote": datetime.datetime.utcnow(),
        })

        db.options.update_one(
            {"_id": ObjectId(option_id)},
            {"$inc": {"nombre_votes": 1}}
        )

        return redirect(f"/poll/{poll_id}/success/")

    poll["id"] = poll_id
    return render(request, "poll_detail.html", {"poll": poll, "options": options})


# ========================= SUCCESS PAGE ==============================

def vote_success(request, poll_id):
    return render(request, "vote_success.html", {"poll_id": poll_id})


# ========================= RESULTS ==============================

def results(request, poll_id):
    poll = db.sondages.find_one({"_id": ObjectId(poll_id)})
    if not poll:
        messages.error(request, "Sondage introuvable.")
        return redirect("/polls/")

    pipeline = [
        {"$match": {"sondage_id": ObjectId(poll_id)}},
        {"$group": {"_id": "$option_id", "votes": {"$sum": 1}}},
        {"$sort": {"votes": -1}},
    ]

    aggregation = list(db.votes.aggregate(pipeline))
    total_votes = sum(item["votes"] for item in aggregation)

    results_list = []
    for item in aggregation:
        option = db.options.find_one({"_id": item["_id"]})
        if option:
            results_list.append({
                "text": option["texte"],
                "votes": item["votes"],
                "percentage": round(item["votes"] * 100 / total_votes, 2) if total_votes else 0,
            })

    poll["id"] = poll_id
    return render(request, "results.html", {"poll": poll, "results": results_list, "total": total_votes})


# ========================= POPULAR  ==============================

def popular_polls(request):
    pipeline = [
        {"$group": {"_id": "$sondage_id", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
        {"$limit": 10},
    ]

    agg = list(db.votes.aggregate(pipeline))

    polls = []
    for row in agg:
        poll = db.sondages.find_one({"_id": row["_id"]})
        if poll:
            polls.append({
                "titre": poll["titre"],
                "votes": row["count"],
                "id": str(poll["_id"]),
            })

    return render(request, "popular_polls.html", {"polls": polls})


# ========================= MY VOTES ==============================

def my_votes(request):
    if "user" not in request.session:
        messages.error(request, "Vous devez être connecté.")
        return redirect("/login/")

    username = request.session["user"]
    votes = list(db.votes.find({"utilisateur_id": username}))

    for v in votes:
        # --- Récupération du sondage ---
        poll = db.sondages.find_one({"_id": v["sondage_id"]})
        v["poll_titre"] = poll["titre"] if poll else "[Sondage supprimé]"

        # --- Récupération de l'option choisie ---
        option_id = v["option_id"]

        # Cas 1 : option_id est une chaîne → on affiche directement (ex: "Python")
        if isinstance(option_id, str):
            v["option_text"] = option_id

        # Cas 2 : option_id est un ObjectId → on cherche dans la collection options
        else:
            option = db.options.find_one({"_id": option_id})
            v["option_text"] = option["texte"] if option else "[Option supprimée]"

        # Formatage date
        v["date_vote"] = v.get("date_vote")

    return render(request, "my_votes.html", {"votes": votes})

def admin_required(view_func):
    def wrapper(request, *args, **kwargs):
        user = db.utilisateurs.find_one({"username": request.session.get("user")})
        if not user or user.get("role") != "ADMIN":
            messages.error(request, "Accès réservé à l'administrateur.")
            return redirect("/dashboard/")
        return view_func(request, *args, **kwargs)
    return wrapper

# ========================= ADMIN ==============================

@admin_required
def admin_polls(request):
    polls = list(db.sondages.find({}))

    for p in polls:
        p["id"] = str(p["_id"])
        p["date_creation"] = p.get("date_creation", "")
    
    return render(request, "admin_polls.html", {"polls": polls})

@admin_required
def admin_create_poll(request):
    if request.method == "POST":
        titre = request.POST.get("titre")
        description = request.POST.get("description")
        options = request.POST.getlist("options[]")

        poll_id = db.sondages.insert_one({
            "titre": titre,
            "description": description,
            "statut": "ouvert",
            "date_creation": datetime.datetime.utcnow(),
            "createur": request.session.get("user", "admin"),
        }).inserted_id

        # Nettoyage des options et insertion si présentes
        cleaned = [o.strip() for o in options if isinstance(o, str) and o.strip()]
        if cleaned:
            for opt in cleaned:
                db.options.insert_one({
                    "sondage_id": poll_id,
                    "texte": opt,
                    "nombre_votes": 0,
                })

            messages.success(request, "Sondage et options créés avec succès.")
            return redirect("/admin/polls/")
        else:
            messages.success(request, "Sondage créé ! Ajoutez maintenant les options.")
            return redirect(f"/admin/poll/{poll_id}/edit/")

    return render(request, "admin_create_poll.html")

@admin_required
def admin_edit_poll(request, poll_id):
    poll = db.sondages.find_one({"_id": ObjectId(poll_id)})

    if not poll:
        messages.error(request, "Sondage introuvable.")
        return redirect("/admin/polls/")

    if request.method == "POST":
        # Mise à jour titre/description
        db.sondages.update_one(
            {"_id": ObjectId(poll_id)},
            {"$set": {
                "titre": request.POST.get("titre"),
                "description": request.POST.get("description")
            }}
        )
        messages.success(request, "Sondage mis à jour.")
        return redirect(request.path)

    # Récupération des options
    options = list(db.options.find({"sondage_id": ObjectId(poll_id)}))
    for o in options:
        o["id"] = str(o["_id"])

    # Ajouter l'ID au poll pour éviter l'erreur de template
    poll["id"] = poll_id
    del poll["_id"]

    return render(request, "admin_edit_poll.html", {
        "poll": poll,
        "options": options
    })

@admin_required
def admin_add_option(request, poll_id):
    texte = request.POST.get("texte")

    db.options.insert_one({
        "sondage_id": ObjectId(poll_id),
        "texte": texte,
        "nombre_votes": 0
    })

    messages.success(request, "Option ajoutée.")
    return redirect(f"/admin/poll/{poll_id}/edit/")

@admin_required
def admin_delete_poll(request, poll_id):
    db.sondages.delete_one({"_id": ObjectId(poll_id)})
    db.options.delete_many({"sondage_id": ObjectId(poll_id)})
    db.votes.delete_many({"sondage_id": ObjectId(poll_id)})

    messages.success(request, "Sondage supprimé.")
    return redirect("/admin/polls/")

@admin_required
def admin_toggle_poll(request, poll_id):
    poll = db.sondages.find_one({"_id": ObjectId(poll_id)})

    if not poll:
        messages.error(request, "Sondage introuvable.")
        return redirect("/admin/polls/")

    new_state = "fermé" if poll.get("statut") == "ouvert" else "ouvert"

    db.sondages.update_one(
        {"_id": ObjectId(poll_id)},
        {"$set": {"statut": new_state}}
    )

    messages.success(request, f"Sondage maintenant {new_state}.")
    return redirect("/admin/polls/")

@admin_required
def admin_poll_stats(request, poll_id):
    poll = db.sondages.find_one({"_id": ObjectId(poll_id)})

    if not poll:
        messages.error(request, "Sondage introuvable.")
        return redirect("/admin/polls/")

    # 1. RÉCUPÉRATION DES VOTES PAR OPTION
    pipeline = [
        {"$match": {"sondage_id": ObjectId(poll_id)}},
        {"$group": {"_id": "$option_id", "votes": {"$sum": 1}}},
        {"$sort": {"votes": -1}}
    ]

    aggregation_results = list(db.votes.aggregate(pipeline))
    total_votes_poll = sum(item["votes"] for item in aggregation_results)

    options_data = []
    for item in aggregation_results:
        option = db.options.find_one({"_id": item["_id"]})
        if option:
            options_data.append({
                "texte": option["texte"],
                "votes": item["votes"],
                "pourcentage": round((item["votes"] * 100) / total_votes_poll, 1) if total_votes_poll > 0 else 0
            })

    # 2. LOGIQUE DE PARTICIPATION (LISTE DES NOMS)
    # Récupérer tous les utilisateurs enregistrés
    tous_utilisateurs = list(db.utilisateurs.find({}, {"username": 1}))
    tous_pseudos = [u["username"] for u in tous_utilisateurs]

    # Récupérer les pseudos de ceux qui ont déjà voté pour ce sondage précis
    pseudos_votants = db.votes.distinct("utilisateur_id", {"sondage_id": ObjectId(poll_id)})
    
    # Séparation en deux listes nominatives
    liste_ont_vote = [p for p in tous_pseudos if p in pseudos_votants]
    liste_pas_vote = [p for p in tous_pseudos if p not in pseudos_votants]

    # Données pour le graphique Doughnut (Chart.js)
    total_users = len(tous_pseudos)
    total_voters = len(liste_ont_vote)
    total_non_voters = total_users - total_voters

    # On prépare un objet stats qui contient les données pour les barres de progression
    # pour que ton template actuel continue de fonctionner
    stats_pour_template = [{
        "poll": poll,
        "total_votes": total_votes_poll,
        "options_data": options_data
    }]

    return render(request, "admin_stats.html", {
        "poll": poll,
        "stats": stats_pour_template, # Format pour ton ancienne boucle for
        "total_votes": total_votes_poll,
        "total_users": total_users,
        "total_voters": total_voters,
        "total_non_voters": total_non_voters,
        "liste_ont_vote": liste_ont_vote,
        "liste_pas_vote": liste_pas_vote
    })


# ========================= PASSWORD RESET (Code) ==============================
def forgot_password(request):
    """Page pour demander un code de réinitialisation (Option C).
    Génère un code à 6 chiffres, l'enregistre dans la collection `password_resets`
    et l'affiche à l'écran (pas d'email configuré).
    """
    if request.method == "POST":
        email = request.POST.get("email")

        # On accepte soit email soit username stocké comme email
        user = db.utilisateurs.find_one({"email": email}) or db.utilisateurs.find_one({"username": email})

        if not user:
            messages.error(request, "Aucun utilisateur trouvé pour cet email/nom d'utilisateur.")
            return render(request, "forgot_password.html")

        code = "".join(random.choices("0123456789", k=6))
        expires = datetime.datetime.utcnow() + datetime.timedelta(minutes=15)
        expires_iso = expires.isoformat() + 'Z'

        db.password_resets.insert_one({
            "username": user["username"],
            "email": user.get("email", user["username"]),
            "code": code,
            "expires_at": expires,
            "used": False,
            "created_at": datetime.datetime.utcnow(),
        })

        # Log the generated code to the server log (helpful for admins during development)
        logger = logging.getLogger(__name__)
        logger.info(f"Password reset code generated for user={user['username']} email={user.get('email')} code={code} expires={expires_iso}")

        # On affiche le code directement (pas d'SMTP configuré)
        return render(request, "forgot_password.html", {"show_code": True, "code": code, "email": user.get("email", user["username"]), "expires_iso": expires_iso})

    return render(request, "forgot_password.html")


def reset_password(request):
    """Page pour saisir le code et définir un nouveau mot de passe."""
    if request.method == "POST":
        email = request.POST.get("email")
        code = request.POST.get("code")
        new_password = request.POST.get("new_password")

        if not (email and code and new_password):
            messages.error(request, "Tous les champs sont requis.")
            return render(request, "reset_password.html")

        reset = db.password_resets.find_one({"email": email, "code": code, "used": False})
        if not reset:
            messages.error(request, "Code invalide ou déjà utilisé.")
            return render(request, "reset_password.html")

        if reset.get("expires_at") and reset["expires_at"] < datetime.datetime.utcnow():
            messages.error(request, "Le code a expiré. Demandez-en un nouveau.")
            return render(request, "reset_password.html")

        # Mettre à jour le mot de passe (selon l'implémentation existante, mot de passe en clair)
        db.utilisateurs.update_one({"username": reset["username"]}, {"$set": {"password": new_password}})

        # Marquer le reset comme utilisé
        db.password_resets.update_one({"_id": reset["_id"]}, {"$set": {"used": True}})

        messages.success(request, "Mot de passe réinitialisé avec succès. Connectez-vous.")
        return redirect("/login/")

    # If GET, allow prefill via query params (email, code, expires)
    if request.method == "GET":
        email_q = request.GET.get("email")
        code_q = request.GET.get("code")
        expires_q = request.GET.get("expires")
        return render(request, "reset_password.html", {"prefill_email": email_q, "prefill_code": code_q, "expires_iso": expires_q})

    return render(request, "reset_password.html")



