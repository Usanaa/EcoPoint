// ========== THEME MANAGEMENT ==========
const ThemeManager = {
    init() {
        const saved = localStorage.getItem('ecopoints-theme');
        const theme = saved || 'light';
        this.apply(theme);
        this.updateButtons(theme);
    },

    apply(theme) {
        let actualTheme = theme;
        if (theme === 'system') {
            actualTheme = window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
        }
        document.documentElement.setAttribute('data-theme', actualTheme);
        document.body.setAttribute('data-theme', actualTheme);
        localStorage.setItem('ecopoints-theme', theme);
    },

    set(theme) {
        this.apply(theme);
        this.updateButtons(theme);
    },

    updateButtons(theme) {
        document.querySelectorAll('[data-theme-btn]').forEach(btn => {
            btn.classList.toggle('active', btn.dataset.themeBtn === theme);
        });
    }
};

// ========== NOTIFICATIONS ==========
function toggleNotifications() {
    const dropdown = document.getElementById('notifDropdown');
    if (dropdown) dropdown.classList.toggle('show');
}

function closeNotifications(e) {
    const dropdown = document.getElementById('notifDropdown');
    const btn = document.querySelector('.notif-toggle-btn');
    if (dropdown && !dropdown.contains(e.target) && !btn?.contains(e.target)) {
        dropdown.classList.remove('show');
    }
}

// ========== SIDEBAR TOGGLE (MOBILE) ==========
function toggleSidebar() {
    document.querySelector('.sidebar')?.classList.toggle('show');
}

// ========== AUTO-DISMISS FLASH ==========
document.addEventListener('DOMContentLoaded', () => {
    ThemeManager.init();

    // System theme change listener
    window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', (e) => {
        if (localStorage.getItem('ecopoints-theme') === 'system') {
            ThemeManager.apply('system');
        }
    });

    // Auto-dismiss flash messages
    setTimeout(() => {
        document.querySelectorAll('.flash-msg').forEach(el => {
            el.style.opacity = '0';
            setTimeout(() => el.remove(), 300);
        });
    }, 4000);

    // Close notifications on outside click
    document.addEventListener('click', closeNotifications);

    // Initialize charts if present
    initCharts();
});

// ========== CHART INITIALIZATION ==========
function initCharts() {
    // Monthly recycling chart
    const monthlyCtx = document.getElementById('monthlyChart');
    if (monthlyCtx && window.monthlyData) {
        new Chart(monthlyCtx, {
            type: 'bar',
            data: {
                labels: window.monthlyData.labels,
                datasets: [{
                    label: 'Recycled (kg)',
                    data: window.monthlyData.values,
                    backgroundColor: 'rgba(34, 197, 94, 0.7)',
                    borderColor: '#15803D',
                    borderWidth: 2,
                    borderRadius: 8
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        grid: { color: getComputedStyle(document.documentElement).getPropertyValue('--border') },
                        ticks: { color: getComputedStyle(document.documentElement).getPropertyValue('--text-muted') }
                    },
                    x: {
                        grid: { display: false },
                        ticks: { color: getComputedStyle(document.documentElement).getPropertyValue('--text-muted') }
                    }
                }
            }
        });
    }

    // Category breakdown chart
    const categoryCtx = document.getElementById('categoryChart');
    if (categoryCtx && window.categoryData) {
        new Chart(categoryCtx, {
            type: 'doughnut',
            data: {
                labels: window.categoryData.labels,
                datasets: [{
                    data: window.categoryData.values,
                    backgroundColor: [
                        '#15803D', '#22C55E', '#4ADE80', '#86EFAC',
                        '#166534', '#16A34A', '#14532D', '#BBF7D0'
                    ],
                    borderWidth: 0
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'bottom',
                        labels: {
                            color: getComputedStyle(document.documentElement).getPropertyValue('--text'),
                            padding: 15,
                            font: { size: 12 }
                        }
                    }
                }
            }
        });
    }

    // Admin monthly trend
    const adminMonthlyCtx = document.getElementById('adminMonthlyChart');
    if (adminMonthlyCtx && window.adminMonthlyData) {
        new Chart(adminMonthlyCtx, {
            type: 'line',
            data: {
                labels: window.adminMonthlyData.labels,
                datasets: [{
                    label: 'Total Recycled (kg)',
                    data: window.adminMonthlyData.kg,
                    borderColor: '#15803D',
                    backgroundColor: 'rgba(34, 197, 94, 0.15)',
                    fill: true,
                    tension: 0.4,
                    borderWidth: 3
                }, {
                    label: 'Submissions',
                    data: window.adminMonthlyData.count,
                    borderColor: '#22C55E',
                    backgroundColor: 'rgba(34, 197, 94, 0.05)',
                    fill: false,
                    tension: 0.4,
                    borderWidth: 2,
                    borderDash: [5, 5]
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        labels: { color: getComputedStyle(document.documentElement).getPropertyValue('--text') }
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        grid: { color: getComputedStyle(document.documentElement).getPropertyValue('--border') },
                        ticks: { color: getComputedStyle(document.documentElement).getPropertyValue('--text-muted') }
                    },
                    x: {
                        grid: { display: false },
                        ticks: { color: getComputedStyle(document.documentElement).getPropertyValue('--text-muted') }
                    }
                }
            }
        });
    }

    // Admin category distribution
    const adminCatCtx = document.getElementById('adminCategoryChart');
    if (adminCatCtx && window.adminCategoryData) {
        new Chart(adminCatCtx, {
            type: 'bar',
            data: {
                labels: window.adminCategoryData.labels,
                datasets: [{
                    label: 'Total kg',
                    data: window.adminCategoryData.values,
                    backgroundColor: '#22C55E',
                    borderRadius: 8
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                indexAxis: 'y',
                plugins: { legend: { display: false } },
                scales: {
                    x: {
                        beginAtZero: true,
                        grid: { color: getComputedStyle(document.documentElement).getPropertyValue('--border') },
                        ticks: { color: getComputedStyle(document.documentElement).getPropertyValue('--text-muted') }
                    },
                    y: {
                        grid: { display: false },
                        ticks: { color: getComputedStyle(document.documentElement).getPropertyValue('--text-muted') }
                    }
                }
            }
        });
    }
}

// ========== CONFIRM ACTIONS ==========
function confirmAction(message) {
    return confirm(message);
}

// ========== FILE UPLOAD PREVIEW ==========
function previewImage(input, previewId) {
    const preview = document.getElementById(previewId);
    if (input.files && input.files[0]) {
        const reader = new FileReader();
        reader.onload = (e) => {
            preview.src = e.target.result;
            preview.style.display = 'block';
        };
        reader.readAsDataURL(input.files[0]);
    }
}