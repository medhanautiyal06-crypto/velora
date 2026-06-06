// main.js - Global UI Logic

document.addEventListener('DOMContentLoaded', () => {
    updateNavbar();
});

function updateNavbar() {
    const navContainer = document.getElementById('nav-links-container');
    if (!navContainer) return;

    const isAuthenticated = ApiService.isAuthenticated();
    const user = ApiService.getUser();

    if (isAuthenticated && user) {
        let dashboardLink = user.role === 'admin' ? '/admin/dashboard' : '/dashboard';
        
        navContainer.innerHTML = `
            <li><a href="/" class="nav-link">Home</a></li>
            <li><a href="${dashboardLink}" class="nav-link">Dashboard</a></li>
            <li><span class="nav-link" style="color: var(--text-muted);">Hi, ${user.name.split(' ')[0]}</span></li>
            <li><button onclick="logout()" class="btn btn-outline" style="padding: 0.5rem 1rem;">Logout</button></li>
        `;
    } else {
        navContainer.innerHTML = `
            <li><a href="/" class="nav-link">Home</a></li>
            <li><a href="/login" class="btn btn-outline" style="padding: 0.5rem 1rem;">Login</a></li>
            <li><a href="/register" class="btn btn-primary" style="padding: 0.5rem 1rem;">Register</a></li>
        `;
    }
}

function logout() {
    ApiService.clearAuth();
    window.location.href = '/login';
}

function showAlert(message, type = 'error') {
    const alertEl = document.getElementById('alert-message');
    if (!alertEl) return;
    
    alertEl.textContent = message;
    alertEl.className = `alert alert-${type}`;
    alertEl.style.display = 'block';
    
    setTimeout(() => {
        alertEl.style.display = 'none';
    }, 5000);
}
