class WallpaperGenerator {
    constructor() {
        this.form = document.getElementById('wallpaperForm');
        this.generateBtn = document.getElementById('generateBtn');
        this.downloadBtn = document.getElementById('downloadBtn');
        this.wallpaperImage = document.getElementById('wallpaperImage');
        this.wallpaperContainer = document.getElementById('wallpaperContainer');
        this.placeholder = document.getElementById('placeholder');
        this.alertContainer = document.getElementById('alertContainer');
        this.progressBar = document.getElementById('progressBar');
        this.progressFill = document.getElementById('progressFill');
        this.blurSlider = document.getElementById('backgroundBlur');
        this.blurValue = document.getElementById('blurValue');
        this.starmapToggle = document.getElementById('useStarmap');
        this.starmapOptions = document.getElementById('starmapOptions');
        this.locationInput = document.getElementById('location');
        
        this.currentFilename = null;
        this.isGenerating = false;
        
        this.init();
    }

    init() {
        this.form.addEventListener('submit', this.handleSubmit.bind(this));
        this.blurSlider.addEventListener('input', this.updateBlurValue.bind(this));
        this.wallpaperImage.addEventListener('click', this.downloadWallpaper.bind(this));
        this.downloadBtn.addEventListener('click', this.downloadWallpaper.bind(this));
        this.starmapToggle.addEventListener('change', this.toggleStarmapOptions.bind(this));
        
        // Add keyboard shortcuts
        document.addEventListener('keydown', this.handleKeyboard.bind(this));
        
        // Add form validation
        this.addFormValidation();
        
        // Set default dates
        this.setDefaultDates();
        
        // Add visual feedback for interactions
        this.addInteractionFeedback();
        
        // Add location suggestions
        this.addLocationSuggestions();
    }

    setDefaultDates() {
        const today = new Date();
        const lastMonth = new Date(today.getFullYear(), today.getMonth() - 1, today.getDate());
        
        document.getElementById('date1').value = lastMonth.toISOString().split('T')[0];
        document.getElementById('date2').value = today.toISOString().split('T')[0];
    }

    toggleStarmapOptions() {
        if (this.starmapToggle.checked) {
            this.starmapOptions.classList.add('show');
            this.showAlert('Star map will be generated based on the selected date and location 🌟', 'info');
        } else {
            this.starmapOptions.classList.remove('show');
        }
    }

    addLocationSuggestions() {
        const suggestions = [
            'New York, USA',
            'London, UK',
            'Paris, France',
            'Tokyo, Japan',
            'Sydney, Australia',
            'Cairo, Egypt',
            'Mumbai, India',
            'São Paulo, Brazil',
            'Moscow, Russia',
            'Lahore, Pakistan'
        ];

        this.locationInput.addEventListener('input', (e) => {
            const value = e.target.value.toLowerCase();
            if (value.length > 2) {
                const matches = suggestions.filter(city => 
                    city.toLowerCase().includes(value)
                );
                
                if (matches.length > 0) {
                    this.showLocationSuggestions(matches);
                }
            } else {
                this.hideLocationSuggestions();
            }
        });

        this.locationInput.addEventListener('blur', () => {
            setTimeout(() => this.hideLocationSuggestions(), 200);
        });
    }

    showLocationSuggestions(suggestions) {
        this.hideLocationSuggestions();
        
        const suggestionsList = document.createElement('div');
        suggestionsList.className = 'location-suggestions';
        suggestionsList.style.cssText = `
            position: absolute;
            top: 100%;
            left: 0;
            right: 0;
            background: rgba(0, 0, 0, 0.9);
            border: 1px solid var(--border);
            border-radius: 8px;
            max-height: 200px;
            overflow-y: auto;
            z-index: 1000;
            margin-top: 4px;
        `;

        suggestions.forEach(suggestion => {
            const item = document.createElement('div');
            item.textContent = suggestion;
            item.style.cssText = `
                padding: 12px 16px;
                cursor: pointer;
                transition: background 0.2s ease;
                border-bottom: 1px solid var(--border);
            `;
            
            item.addEventListener('mouseenter', () => {
                item.style.background = 'rgba(99, 102, 241, 0.2)';
            });
            
            item.addEventListener('mouseleave', () => {
                item.style.background = 'transparent';
            });
            
            item.addEventListener('click', () => {
                this.locationInput.value = suggestion;
                this.hideLocationSuggestions();
            });
            
            suggestionsList.appendChild(item);
        });

        this.locationInput.parentElement.style.position = 'relative';
        this.locationInput.parentElement.appendChild(suggestionsList);
    }

    hideLocationSuggestions() {
        const existing = this.locationInput.parentElement.querySelector('.location-suggestions');
        if (existing) {
            existing.remove();
        }
    }

    addFormValidation() {
        const date1Input = document.getElementById('date1');
        const date2Input = document.getElementById('date2');
        
        const validateDates = () => {
            const date1 = new Date(date1Input.value);
            const date2 = new Date(date2Input.value);
            const today = new Date();
            
            // Check if dates are in the future
            if (date1 > today || date2 > today) {
                this.showAlert('Please select dates that are not in the future', 'warning');
                return false;
            }
            
            // Check if dates are too far apart (optional)
            const daysDiff = Math.abs(date2 - date1) / (1000 * 60 * 60 * 24);
            if (daysDiff > 365 * 10) { // 10 years
                this.showAlert('Please select dates within 10 years of each other', 'warning');
                return false;
            }
            
            return true;
        };
        
        date1Input.addEventListener('change', validateDates);
        date2Input.addEventListener('change', validateDates);
        
        // Validate location if starmap is enabled
        this.locationInput.addEventListener('blur', () => {
            if (this.starmapToggle.checked && !this.locationInput.value.trim()) {
                this.showAlert('Please enter a location for star map generation', 'warning');
            }
        });
    }

    addInteractionFeedback() {
        // Add ripple effect to buttons
        const buttons = document.querySelectorAll('.btn');
        buttons.forEach(button => {
            button.addEventListener('click', this.createRipple.bind(this));
        });
        
        // Add hover effects to cards
        const cards = document.querySelectorAll('.card');
        cards.forEach(card => {
            card.addEventListener('mouseenter', () => {
                card.style.transform = 'translateY(-12px) scale(1.02)';
            });
            card.addEventListener('mouseleave', () => {
                card.style.transform = '';
            });
        });
    }

    createRipple(event) {
        const button = event.currentTarget;
        const ripple = document.createElement('span');
        const rect = button.getBoundingClientRect();
        const size = Math.max(rect.width, rect.height);
        const x = event.clientX - rect.left - size / 2;
        const y = event.clientY - rect.top - size / 2;
        
        ripple.style.width = ripple.style.height = size + 'px';
        ripple.style.left = x + 'px';
        ripple.style.top = y + 'px';
        ripple.classList.add('ripple');
        
        button.appendChild(ripple);
        
        setTimeout(() => {
            ripple.remove();
        }, 600);
    }

    handleKeyboard(event) {
        // Ctrl/Cmd + Enter to generate
        if ((event.ctrlKey || event.metaKey) && event.key === 'Enter') {
            event.preventDefault();
            if (!this.isGenerating) {
                this.form.dispatchEvent(new Event('submit'));
            }
        }
        
        // Escape to clear alerts
        if (event.key === 'Escape') {
            this.clearAlerts();
        }
    }

    updateBlurValue() {
        this.blurValue.textContent = this.blurSlider.value;
        
        // Add visual preview of blur value
        const intensity = parseInt(this.blurSlider.value);
        const color = intensity > 5 ? '#f59e0b' : '#6366f1';
        this.blurValue.style.color = color;
        this.blurValue.style.fontWeight = intensity > 0 ? 'bold' : 'normal';
    }

    showAlert(message, type = 'error') {
        this.clearAlerts();
        
        const alert = document.createElement('div');
        alert.className = `alert alert-${type}`;
        alert.innerHTML = `
            <div style="display: flex; align-items: center; gap: 12px;">
                <span style="font-size: 1.2em;">${this.getAlertIcon(type)}</span>
                <span>${message}</span>
                <button onclick="this.parentElement.parentElement.remove()" 
                        style="margin-left: auto; background: none; border: none; color: inherit; cursor: pointer; font-size: 1.2em;">×</button>
            </div>
        `;
        
        this.alertContainer.appendChild(alert);
        
        // Auto-remove after 5 seconds
        setTimeout(() => {
            if (alert.parentElement) {
                alert.remove();
            }
        }, 5000);
    }

    getAlertIcon(type) {
        const icons = {
            error: '⚠️',
            success: '✅',
            warning: '⚡',
            info: 'ℹ️'
        };
        return icons[type] || icons.info;
    }

    clearAlerts() {
        this.alertContainer.innerHTML = '';
    }

    showProgress() {
        this.progressBar.style.display = 'block';
        this.progressFill.style.width = '0%';
        
        // Enhanced progress simulation for starmap generation
        let progress = 0;
        const isStarmap = this.starmapToggle.checked;
        
        const phases = isStarmap ? [
            { duration: 800, increment: 15 }, // Initial setup
            { duration: 2000, increment: 25 }, // Loading astronomical data
            { duration: 1500, increment: 20 }, // Generating star map
            { duration: 1200, increment: 20 }, // Fetching moon data
            { duration: 1000, increment: 20 }  // Final composition
        ] : [
            { duration: 500, increment: 20 }, // Initial setup
            { duration: 1500, increment: 40 }, // Fetching moon data
            { duration: 1000, increment: 25 }, // Processing images
            { duration: 800, increment: 15 }   // Final generation
        ];
        
        let phaseIndex = 0;
        let phaseProgress = 0;
        
        const interval = setInterval(() => {
            if (phaseIndex >= phases.length) {
                progress = 90; // Stop at 90% until actual completion
                this.progressFill.style.width = progress + '%';
                return;
            }
            
            const currentPhase = phases[phaseIndex];
            phaseProgress += (currentPhase.increment / (currentPhase.duration / 100));
            
            if (phaseProgress >= currentPhase.increment) {
                progress += currentPhase.increment;
                phaseIndex++;
                phaseProgress = 0;
            } else {
                progress += phaseProgress / currentPhase.increment * currentPhase.increment * 0.01;
            }
            
            this.progressFill.style.width = Math.min(progress, 90) + '%';
        }, 100);
        
        return interval;
    }

    hideProgress(interval) {
        clearInterval(interval);
        this.progressFill.style.width = '100%';
        
        setTimeout(() => {
            this.progressBar.style.display = 'none';
            this.progressFill.style.width = '0%';
        }, 800);
    }

    setLoading(loading) {
        this.isGenerating = loading;
        
        if (loading) {
            this.generateBtn.disabled = true;
            this.generateBtn.classList.add('btn-loading');
            this.generateBtn.setAttribute('aria-label', 'Generating wallpaper...');
        } else {
            this.generateBtn.disabled = false;
            this.generateBtn.classList.remove('btn-loading');
            this.generateBtn.setAttribute('aria-label', 'Generate wallpaper');
        }
    }

    async handleSubmit(event) {
        event.preventDefault();
        
        if (this.isGenerating) return;
        
        this.clearAlerts();
        this.setLoading(true);
        
        const progressInterval = this.showProgress();
        
        try {
            const formData = new FormData(this.form);
            const data = {
                date1: formData.get('date1'),
                date2: formData.get('date2'),
                include_text: formData.get('include_text') === 'on',
                background_blur: parseInt(formData.get('background_blur')),
                use_starmap: formData.get('use_starmap') === 'on',
                starmap_date: formData.get('starmap_date') || 'date1',
                location: formData.get('location') || 'Lahore, Pakistan'
            };

            // Validate data before sending
            if (!data.date1 || !data.date2) {
                throw new Error('Please select both dates');
            }

            if (data.use_starmap && !data.location.trim()) {
                throw new Error('Please enter a location for star map generation');
            }

            const response = await fetch('/generate', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(data)
            });

            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }

            const result = await response.json();

            if (result.success) {
                await this.showWallpaper(result.wallpaper_path, result.filename);
                const starmapMsg = data.use_starmap ? ' with custom star map' : '';
                this.showAlert(`Wallpaper generated successfully${starmapMsg}! 🎉`, 'success');
            } else {
                throw new Error(result.error || 'Failed to generate wallpaper');
            }
        } catch (error) {
            console.error('Error:', error);
            this.showAlert(error.message || 'Failed to generate wallpaper. Please try again.', 'error');
        } finally {
            this.setLoading(false);
            this.hideProgress(progressInterval);
        }
    }

    async showWallpaper(imagePath, filename) {
        this.currentFilename = filename;
        
        // Create a new image element to ensure fresh loading
        const newImage = new Image();
        
        return new Promise((resolve, reject) => {
            newImage.onload = () => {
                // Update the existing image with new source
                this.wallpaperImage.src = newImage.src + '?t=' + Date.now(); // Cache busting
                this.wallpaperImage.alt = `Moon wallpaper: ${filename}`;
                
                // Update download button
                this.downloadBtn.onclick = () => this.downloadFile(filename);
                
                // Show the wallpaper container
                this.placeholder.style.display = 'none';
                this.wallpaperContainer.classList.add('show');
                
                // Add loading animation
                this.wallpaperImage.style.opacity = '0';
                this.wallpaperImage.style.transform = 'scale(0.9)';
                
                setTimeout(() => {
                    this.wallpaperImage.style.transition = 'all 0.5s cubic-bezier(0.4, 0, 0.2, 1)';
                    this.wallpaperImage.style.opacity = '1';
                    this.wallpaperImage.style.transform = 'scale(1)';
                }, 100);
                
                resolve();
            };
            
            newImage.onerror = () => {
                reject(new Error('Failed to load wallpaper image'));
            };
            
            // Add cache busting to ensure fresh image
            newImage.src = imagePath + '?t=' + Date.now();
        });
    }

    downloadWallpaper() {
        if (this.currentFilename) {
            this.downloadFile(this.currentFilename);
        } else {
            this.showAlert('No wallpaper available for download', 'warning');
        }
    }

    downloadFile(filename) {
        try {
            const link = document.createElement('a');
            link.href = `/download/${encodeURIComponent(filename)}`;
            link.download = filename;
            link.style.display = 'none';
            
            document.body.appendChild(link);
            link.click();
            document.body.removeChild(link);
            
            this.showAlert('Download started! 📥', 'success');
        } catch (error) {
            console.error('Download error:', error);
            this.showAlert('Failed to download wallpaper', 'error');
        }
    }

    // Utility method to format file size
    formatFileSize(bytes) {
        if (bytes === 0) return '0 Bytes';
        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    }

    // Method to get wallpaper info
    async getWallpaperInfo() {
        if (!this.currentFilename) return null;
        
        try {
            const response = await fetch(`/static/${this.currentFilename}`, { method: 'HEAD' });
            const contentLength = response.headers.get('content-length');
            
            return {
                filename: this.currentFilename,
                size: contentLength ? this.formatFileSize(parseInt(contentLength)) : 'Unknown',
                lastModified: response.headers.get('last-modified')
            };
        } catch (error) {
            console.error('Error getting wallpaper info:', error);
            return null;
        }
    }
}

// Add CSS for ripple effect and new styles
const style = document.createElement('style');
style.textContent = `
    .btn {
        position: relative;
        overflow: hidden;
    }
    
    .ripple {
        position: absolute;
        border-radius: 50%;
        background: rgba(255, 255, 255, 0.3);
        transform: scale(0);
        animation: ripple-animation 0.6s linear;
        pointer-events: none;
    }
    
    @keyframes ripple-animation {
        to {
            transform: scale(4);
            opacity: 0;
        }
    }
    
    .alert-info {
        background: rgba(59, 130, 246, 0.15);
        border-color: #3b82f6;
        color: #93c5fd;
    }
`;
document.head.appendChild(style);

// Initialize the application when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    new WallpaperGenerator();
});

// Add service worker for offline functionality (optional)
if ('serviceWorker' in navigator) {
    window.addEventListener('load', () => {
        navigator.serviceWorker.register('/sw.js')
            .then(registration => {
                console.log('SW registered: ', registration);
            })
            .catch(registrationError => {
                console.log('SW registration failed: ', registrationError);
            });
    });
}
