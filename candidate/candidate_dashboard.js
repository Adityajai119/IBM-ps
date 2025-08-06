// Global variables
let currentUser = null;
const API_BASE_URL = 'http://localhost:8000';

// DOM elements
const sidebarToggle = document.getElementById('sidebarToggle');
const sidebar = document.querySelector('.sidebar');
const logoutBtn = document.getElementById('logoutBtn');
const usernameSpan = document.getElementById('username');

// Initialize dashboard
document.addEventListener('DOMContentLoaded', function() {
    initializeDashboard();
    setupEventListeners();
    loadUserData();
    animateSkillBars();
});

function initializeDashboard() {
    // Check authentication
    const token = localStorage.getItem('token');
    const userRole = localStorage.getItem('userRole');
    const username = localStorage.getItem('username');
    
    if (!token || userRole !== 'Candidate') {
        window.location.href = '../index.html';
        return;
    }
    
    // Set username
    if (username && usernameSpan) {
        usernameSpan.textContent = username;
    }
    
    // Add entrance animations
    setTimeout(() => {
        document.querySelectorAll('.stat-card').forEach((card, index) => {
            setTimeout(() => {
                card.style.opacity = '1';
                card.style.transform = 'translateY(0)';
            }, index * 100);
        });
    }, 300);
}

function setupEventListeners() {
    // Sidebar toggle for mobile
    if (sidebarToggle) {
        sidebarToggle.addEventListener('click', toggleSidebar);
    }
    
    // Logout functionality
    if (logoutBtn) {
        logoutBtn.addEventListener('click', handleLogout);
    }
    
    // Navigation items
    document.querySelectorAll('.nav-item').forEach(item => {
        item.addEventListener('click', handleNavigation);
    });
    
    // Responsive sidebar
    window.addEventListener('resize', handleResize);
    
    // Close sidebar on outside click (mobile)
    document.addEventListener('click', handleOutsideClick);
    
    // Keyboard navigation
    document.addEventListener('keydown', handleKeyboardNavigation);
}

function toggleSidebar() {
    sidebar.classList.toggle('open');
}

function handleLogout() {
    // Show confirmation
    if (confirm('Are you sure you want to logout?')) {
        // Clear local storage
        localStorage.removeItem('token');
        localStorage.removeItem('userRole');
        localStorage.removeItem('username');
        
        // Show logout message
        showNotification('Logged out successfully', 'success');
        
        // Redirect to login page
        setTimeout(() => {
            window.location.href = '../index.html';
        }, 1000);
    }
}

function handleNavigation(e) {
    // Remove active class from all nav items
    document.querySelectorAll('.nav-item').forEach(item => {
        item.classList.remove('active');
    });
    
    // Add active class to clicked item
    e.currentTarget.classList.add('active');
    
    // Close sidebar on mobile after navigation
    if (window.innerWidth <= 768) {
        sidebar.classList.remove('open');
    }
}

function handleResize() {
    if (window.innerWidth > 768) {
        sidebar.classList.remove('open');
    }
}

function handleOutsideClick(e) {
    if (window.innerWidth <= 768 && 
        sidebar.classList.contains('open') && 
        !sidebar.contains(e.target) && 
        !sidebarToggle.contains(e.target)) {
        sidebar.classList.remove('open');
    }
}

function handleKeyboardNavigation(e) {
    // ESC key to close sidebar
    if (e.key === 'Escape' && sidebar.classList.contains('open')) {
        sidebar.classList.remove('open');
    }
    
    // Alt + M to toggle sidebar
    if (e.altKey && e.key === 'm') {
        e.preventDefault();
        toggleSidebar();
    }
}

async function loadUserData() {
    const token = localStorage.getItem('token');
    const username = localStorage.getItem('username');
    
    if (!token || !username) return;
    
    try {
        // Load user profile data
        const response = await fetch(`${API_BASE_URL}/api/users/${username}`, {
            headers: {
                'Authorization': `Bearer ${token}`,
                'Content-Type': 'application/json'
            }
        });
        
        if (response.ok) {
            const userData = await response.json();
            updateDashboardData(userData);
        }
    } catch (error) {
        console.error('Error loading user data:', error);
    }
}

function updateDashboardData(userData) {
    // Update skill progress based on user data
    if (userData.skills) {
        updateSkillProgress(userData.skills);
    }
    
    // Update stats (this would typically come from API)
    updateStats();
    
    // Update recent activity
    updateRecentActivity();
}

function updateSkillProgress(skillsString) {
    const skills = skillsString.split(',').map(skill => skill.trim());
    const skillItems = document.querySelectorAll('.skill-item');
    
    skillItems.forEach((item, index) => {
        if (skills[index]) {
            const skillName = item.querySelector('.skill-info span:first-child');
            if (skillName) {
                skillName.textContent = skills[index];
            }
        }
    });
}

function updateStats() {
    // This would typically fetch real data from the API
    const stats = [
        { value: Math.floor(Math.random() * 20) + 5, element: '.stat-card:nth-child(1) h3' },
        { value: Math.floor(Math.random() * 15) + 3, element: '.stat-card:nth-child(2) h3' },
        { value: Math.floor(Math.random() * 20) + 70, element: '.stat-card:nth-child(3) h3' },
        { value: Math.floor(Math.random() * 8) + 1, element: '.stat-card:nth-child(4) h3' }
    ];
    
    stats.forEach(stat => {
        const element = document.querySelector(stat.element);
        if (element) {
            animateNumber(element, 0, stat.value, 1000);
        }
    });
}

function updateRecentActivity() {
    // This would typically fetch real activity data from the API
    const activities = [
        {
            icon: 'fas fa-briefcase',
            title: 'Applied to Software Engineer at TechCorp',
            time: '2 hours ago'
        },
        {
            icon: 'fas fa-trophy',
            title: 'Completed JavaScript Assessment',
            time: '1 day ago'
        },
        {
            icon: 'fas fa-eye',
            title: 'Profile viewed by DataWorks',
            time: '2 days ago'
        }
    ];
    
    const activityList = document.querySelector('.activity-list');
    if (activityList) {
        activityList.innerHTML = activities.map(activity => `
            <div class="activity-item">
                <div class="activity-icon">
                    <i class="${activity.icon}"></i>
                </div>
                <div class="activity-content">
                    <h4>${activity.title}</h4>
                    <p>${activity.time}</p>
                </div>
            </div>
        `).join('');
    }
}

function animateNumber(element, start, end, duration) {
    const startTime = performance.now();
    const difference = end - start;
    
    function updateNumber(currentTime) {
        const elapsed = currentTime - startTime;
        const progress = Math.min(elapsed / duration, 1);
        
        // Easing function for smooth animation
        const easeOutQuart = 1 - Math.pow(1 - progress, 4);
        const current = Math.floor(start + (difference * easeOutQuart));
        
        if (element.textContent.includes('%')) {
            element.textContent = current + '%';
        } else {
            element.textContent = current;
        }
        
        if (progress < 1) {
            requestAnimationFrame(updateNumber);
        }
    }
    
    requestAnimationFrame(updateNumber);
}

function animateSkillBars() {
    const skillBars = document.querySelectorAll('.skill-fill');
    
    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                const skillFill = entry.target;
                const width = skillFill.style.width;
                
                // Reset width and animate
                skillFill.style.width = '0%';
                setTimeout(() => {
                    skillFill.style.width = width;
                }, 100);
                
                observer.unobserve(skillFill);
            }
        });
    }, { threshold: 0.5 });
    
    skillBars.forEach(bar => observer.observe(bar));
}

function showNotification(message, type = 'info') {
    // Create notification element
    const notification = document.createElement('div');
    notification.className = `notification ${type}`;
    notification.innerHTML = `
        <div class="notification-content">
            <i class="notification-icon fas ${getNotificationIcon(type)}"></i>
            <span class="notification-message">${message}</span>
        </div>
    `;
    
    // Add styles
    notification.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        background: white;
        border-radius: 8px;
        padding: 16px 20px;
        box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1);
        transform: translateX(400px);
        transition: transform 0.3s ease;
        z-index: 9999;
        max-width: 400px;
        border-left: 4px solid ${getNotificationColor(type)};
    `;
    
    document.body.appendChild(notification);
    
    // Animate in
    setTimeout(() => {
        notification.style.transform = 'translateX(0)';
    }, 100);
    
    // Remove after delay
    setTimeout(() => {
        notification.style.transform = 'translateX(400px)';
        setTimeout(() => {
            document.body.removeChild(notification);
        }, 300);
    }, 4000);
}

function getNotificationIcon(type) {
    const icons = {
        success: 'fa-check-circle',
        error: 'fa-exclamation-circle',
        warning: 'fa-exclamation-triangle',
        info: 'fa-info-circle'
    };
    return icons[type] || icons.info;
}

function getNotificationColor(type) {
    const colors = {
        success: '#10b981',
        error: '#ef4444',
        warning: '#f59e0b',
        info: '#3b82f6'
    };
    return colors[type] || colors.info;
}

// Add smooth scrolling for internal links
document.querySelectorAll('a[href^="#"]').forEach(anchor => {
    anchor.addEventListener('click', function (e) {
        e.preventDefault();
        const target = document.querySelector(this.getAttribute('href'));
        if (target) {
            target.scrollIntoView({
                behavior: 'smooth',
                block: 'start'
            });
        }
    });
});

// Add loading states for navigation
document.querySelectorAll('.nav-item[href]').forEach(link => {
    link.addEventListener('click', function(e) {
        if (this.href && !this.href.includes('#')) {
            // Add loading state
            this.style.opacity = '0.7';
            this.style.pointerEvents = 'none';
            
            // Show loading indicator
            const icon = this.querySelector('i');
            const originalClass = icon.className;
            icon.className = 'fas fa-spinner fa-spin';
            
            // Restore after navigation (fallback)
            setTimeout(() => {
                this.style.opacity = '1';
                this.style.pointerEvents = 'auto';
                icon.className = originalClass;
            }, 2000);
        }
    });
});

// Performance optimization: Lazy load content
function lazyLoadContent() {
    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                // Load content when it comes into view
                const element = entry.target;
                if (element.dataset.src) {
                    element.src = element.dataset.src;
                    element.removeAttribute('data-src');
                }
                observer.unobserve(element);
            }
        });
    });
    
    document.querySelectorAll('[data-src]').forEach(el => {
        observer.observe(el);
    });
}

// Initialize lazy loading
lazyLoadContent();

// Add error handling for network issues
window.addEventListener('online', () => {
    showNotification('Connection restored', 'success');
});

window.addEventListener('offline', () => {
    showNotification('Connection lost. Some features may not work.', 'warning');
});

// Export functions for use in other modules
window.CandidateDashboard = {
    showNotification,
    updateStats,
    loadUserData,
    animateNumber
};