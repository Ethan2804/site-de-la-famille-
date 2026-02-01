// ---------------- Menu latéral ----------------
window.toggleMenu = function () {
    document.getElementById("volet").classList.toggle("open");
    document.querySelector(".dashboard").classList.toggle("shift");
};

// ---------------- Chargement et affichage des utilisateurs ----------------
async function loadUsers() {
    const usersList = document.getElementById("users-list");
    if (!usersList) return;

    usersList.innerHTML = ""; // vide la liste avant de remplir

    try {
        const response = await fetch("/users/status");
        const users = await response.json();

        users.forEach(user => {
            const li = document.createElement("li");
            li.className = user.online ? "online" : "offline";
            li.textContent = user.online
                ? `${user.username} (en ligne)`
                : `${user.username} (dernière connexion : ${formatDateTime(user.last_login)})`;
            usersList.appendChild(li);
        });

        updateCollapsed(); // applique le "voir moins" si nécessaire

    } catch (error) {
        console.error("Erreur lors du chargement des utilisateurs :", error);
    }
}

// ---------------- Formattage date/heure ----------------
function formatDateTime(dateStr) {
    if (!dateStr) return "-";
    const date = new Date(dateStr);
    return `${date.getDate().toString().padStart(2, "0")}/` +
           `${(date.getMonth()+1).toString().padStart(2, "0")} ` +
           `${date.getHours().toString().padStart(2,"0")}:` +
           `${date.getMinutes().toString().padStart(2,"0")}`;
}

// ---------------- Voir plus / Voir moins ----------------
function toggleUsers() {
    const list = document.getElementById("users-list");
    const btn = document.getElementById("toggle-users");
    if (!list || !btn) return;

    list.classList.toggle("collapsed");
    btn.textContent = list.classList.contains("collapsed") ? "Voir plus" : "Voir moins";
}

// ---------------- Masque les utilisateurs supplémentaires si plus de 2 ----------------
function updateCollapsed() {
    const list = document.getElementById("users-list");
    const btn = document.getElementById("toggle-users");
    if (!list || !btn) return;

    if (list.children.length <= 2) {
        btn.style.display = "none"; // pas besoin de bouton si <=2
        list.classList.remove("collapsed");
    } else {
        btn.style.display = "block";
        list.classList.add("collapsed"); // par défaut replié
    }
}

// ---------------- Ping serveur pour mettre à jour la dernière activité ----------------
setInterval(() => fetch("/ping"), 6000);

// ---------------- Initialisation ----------------
document.addEventListener("DOMContentLoaded", () => {
    loadUsers();
});
