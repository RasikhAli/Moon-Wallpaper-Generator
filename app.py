from flask import Flask, render_template, request, send_file, jsonify
import requests
from bs4 import BeautifulSoup
import PIL.Image
from PIL import ImageDraw, ImageFont, ImageFilter, ImageEnhance
from io import BytesIO
import os
from datetime import datetime
import re
import logging
from functools import lru_cache
import hashlib
import matplotlib
matplotlib.use('Agg')  # Use non-interactive backend
import matplotlib.pyplot as plt
from geopy import Nominatim
from timezonefinder import TimezoneFinder
from pytz import timezone, utc
from skyfield.api import Star, load, wgs84
from skyfield.data import hipparcos
from skyfield.projections import build_stereographic_projection

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Constants
WALLPAPER_SIZE = (1080, 1920)
MOON_IMAGE_SIZE = (750, 750)
DEFAULT_FONT_SIZE = 48
STATIC_DIR = "static"
DEFAULT_LOCATION = "Lahore, Pakistan"

class MoonPhaseError(Exception):
    """Custom exception for moon phase related errors"""
    pass

class StarMapError(Exception):
    """Custom exception for star map related errors"""
    pass

# Starmap generation functions
@lru_cache(maxsize=10)
def get_location_coordinates(location):
    """Get coordinates for a location with caching"""
    try:
        locator = Nominatim(user_agent='MoonWallpaperGenerator')
        location_data = locator.geocode(location, timeout=10)
        if not location_data:
            raise StarMapError(f"Location '{location}' not found")
        return location_data.latitude, location_data.longitude
    except Exception as e:
        logger.error(f"Error getting coordinates for {location}: {e}")
        raise StarMapError(f"Failed to get coordinates for location: {location}")

def get_utc_time(when, lat, long):
    """Convert local time to UTC"""
    try:
        dt = datetime.strptime(when, '%Y-%m-%d %H:%M')
        tf = TimezoneFinder()
        timezone_str = tf.timezone_at(lat=lat, lng=long)
        if not timezone_str:
            timezone_str = 'UTC'  # Fallback to UTC
        local = timezone(timezone_str)
        local_dt = local.localize(dt, is_dst=None)
        return local_dt.astimezone(utc)
    except Exception as e:
        logger.error(f"Error converting time: {e}")
        # Fallback to treating as UTC
        return datetime.strptime(when, '%Y-%m-%d %H:%M').replace(tzinfo=utc)

@lru_cache(maxsize=1)
def load_star_data():
    """Load star data with caching"""
    try:
        eph = load('de421.bsp')
        with load.open(hipparcos.URL) as f:
            stars = hipparcos.load_dataframe(f)
        return eph, stars
    except Exception as e:
        logger.error(f"Error loading star data: {e}")
        raise StarMapError("Failed to load astronomical data")

def create_star_map(location, when):
    """Create star map data for given location and time"""
    try:
        lat, long = get_location_coordinates(location)
        utc_dt = get_utc_time(when, lat, long)
        
        eph, stars = load_star_data()

        ts = load.timescale()
        t = ts.from_datetime(utc_dt)
        observer = wgs84.latlon(latitude_degrees=lat, longitude_degrees=long).at(t)
        
        ra, dec, distance = observer.radec()
        center_object = Star(ra=ra, dec=dec)
        
        earth = eph['earth']
        center = earth.at(t).observe(center_object)
        projection = build_stereographic_projection(center)

        star_positions = earth.at(t).observe(Star.from_dataframe(stars))
        stars['x'], stars['y'] = projection(star_positions)
        
        return stars
    except Exception as e:
        logger.error(f"Error creating star map: {e}")
        raise StarMapError(f"Failed to create star map: {str(e)}")

def generate_star_background(location, when, limiting_magnitude=6, max_star_size=50):
    """Generate star map background image"""
    try:
        stars = create_star_map(location, when)
        bright_stars = (stars.magnitude <= limiting_magnitude)
        magnitude = stars['magnitude'][bright_stars]
        
        # Create figure with wallpaper dimensions
        fig_width = WALLPAPER_SIZE[0] / 100  # Convert to inches (assuming 100 DPI)
        fig_height = WALLPAPER_SIZE[1] / 100
        
        fig, ax = plt.subplots(figsize=(fig_width, fig_height), dpi=100)
        fig.patch.set_facecolor('black')
        ax.set_facecolor('black')
        
        # Calculate star sizes
        marker_size = max_star_size * 10 ** (magnitude / -2.5)
        
        # Plot stars
        ax.scatter(stars['x'][bright_stars], stars['y'][bright_stars],
                  s=marker_size, color='white', marker='.', linewidths=0, 
                  alpha=0.8, zorder=2)
        
        # Add some colored stars for variety
        very_bright = magnitude < 2
        if very_bright.any():
            ax.scatter(stars['x'][bright_stars][very_bright], 
                      stars['y'][bright_stars][very_bright],
                      s=marker_size[very_bright] * 1.5, 
                      color='lightblue', marker='*', linewidths=0, 
                      alpha=0.9, zorder=3)

        ax.set_xlim(-1, 1)
        ax.set_ylim(-1, 1)
        ax.axis('off')
        
        # Remove all margins and padding
        plt.subplots_adjust(left=0, right=1, top=1, bottom=0)
        
        # Generate filename
        safe_location = re.sub(r'[^\w\-_]', '_', location)
        safe_when = when.replace(' ', '_').replace(':', '-')
        filename = f"{STATIC_DIR}/starmap_{safe_location}_{safe_when}.png"
        
        # Save with exact wallpaper dimensions
        plt.savefig(filename, dpi=100, bbox_inches='tight', pad_inches=0, 
                   facecolor='black', edgecolor='none')
        plt.close()
        
        # Resize to exact wallpaper dimensions
        img = PIL.Image.open(filename)
        img = img.resize(WALLPAPER_SIZE, PIL.Image.Resampling.LANCZOS)
        img.save(filename, 'PNG', optimize=True)
        
        logger.info(f"Star map background created: {filename}")
        return filename
        
    except Exception as e:
        logger.error(f"Error generating star background: {e}")
        raise StarMapError(f"Failed to generate star background: {str(e)}")

@lru_cache(maxsize=100)
def get_moon_image_url_and_phase(year, month, day):
    """Get moon image URL and phase info with caching and better error handling"""
    url = f"https://lunaf.com/lunar-calendar/{year}/{month:02d}/{day:02d}/"
    
    try:
        response = requests.get(url, timeout=10, headers={
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        response.raise_for_status()
    except requests.RequestException as e:
        logger.error(f"Error accessing Lunaf.com: {e}")
        raise MoonPhaseError(f"Failed to fetch moon data for {year}-{month:02d}-{day:02d}")
    
    soup = BeautifulSoup(response.text, 'html.parser')
    
    # Find moon phase image
    img_figure = soup.find("figure", class_="phs_img")
    if not img_figure:
        raise MoonPhaseError("Moon phase image not found")
    
    img_tag = img_figure.find("img")
    if not img_tag or not img_tag.get("src"):
        raise MoonPhaseError("Moon image source not found")
    
    img_url = img_tag["src"]
    if img_url.startswith("/"):
        img_url = "https://lunaf.com" + img_url
    
    # Extract phase name
    phase_name = "Unknown Phase"
    phase_name_tag = soup.find("figcaption")
    if phase_name_tag:
        bold_tag = phase_name_tag.find("b")
        if bold_tag:
            phase_name = bold_tag.text.strip()
    
    # Extract illumination percentage
    illumination_percent = 0
    phase_section = soup.find("section", id=re.compile(r".*moon.*", re.IGNORECASE))
    if phase_section:
        paragraphs = phase_section.find_all("p")
        for p in paragraphs:
            text = p.text.strip()
            match = re.search(r'(\d+(?:\.\d+)?)%', text)
            if match:
                illumination_percent = float(match.group(1))
                break
    
    return img_url, phase_name, illumination_percent

def download_image(url, max_size=(1000, 1000)):
    """Download and validate image with size limits"""
    try:
        response = requests.get(url, timeout=15, stream=True)
        response.raise_for_status()
        
        # Check content length
        content_length = response.headers.get('content-length')
        if content_length and int(content_length) > 5 * 1024 * 1024:  # 5MB limit
            raise ValueError("Image too large")
        
        image_data = BytesIO()
        for chunk in response.iter_content(chunk_size=8192):
            image_data.write(chunk)
            if image_data.tell() > 5 * 1024 * 1024:  # 5MB limit
                raise ValueError("Image too large")
        
        image_data.seek(0)
        image = PIL.Image.open(image_data)
        
        # Validate image
        if image.size[0] > max_size[0] or image.size[1] > max_size[1]:
            image.thumbnail(max_size, PIL.Image.Resampling.LANCZOS)
        
        return image.convert('RGBA')
    
    except Exception as e:
        logger.error(f"Error downloading image from {url}: {e}")
        raise

def create_neon_text(wallpaper, text, position, font, colors=None):
    """Create neon glow effect for text"""
    if colors is None:
        colors = [(0, 255, 255), (0, 255, 0), (255, 0, 255), (255, 255, 0)]
    
    # Create text layer with glow
    text_layer = PIL.Image.new('RGBA', wallpaper.size, (0, 0, 0, 0))
    text_draw = ImageDraw.Draw(text_layer)
    
    # Add multiple glow layers
    for i in range(8):
        color = colors[i % len(colors)]
        alpha = max(50, 255 - i * 30)
        glow_color = (*color, alpha)
        
        # Offset for glow effect
        offset = i * 2
        for dx in range(-offset, offset + 1):
            for dy in range(-offset, offset + 1):
                text_draw.text((position[0] + dx, position[1] + dy), 
                             text, glow_color, font=font)
    
    # Apply blur for glow effect
    text_layer = text_layer.filter(ImageFilter.GaussianBlur(radius=3))
    
    # Add sharp text on top
    text_draw = ImageDraw.Draw(text_layer)
    text_draw.text(position, text, (255, 255, 255, 255), font=font)
    
    # Composite with wallpaper
    return PIL.Image.alpha_composite(wallpaper.convert('RGBA'), text_layer)

def enhance_moon_image(image):
    """Enhance moon image with better contrast and sharpness"""
    # Enhance contrast
    enhancer = ImageEnhance.Contrast(image)
    image = enhancer.enhance(1.2)
    
    # Enhance sharpness
    enhancer = ImageEnhance.Sharpness(image)
    image = enhancer.enhance(1.1)
    
    return image

def create_wallpaper(date1, date2, include_text=True, background_blur=0, 
                    use_starmap=False, starmap_date='date1', location=DEFAULT_LOCATION):
    """Create wallpaper with enhanced features including optional starmap background"""
    try:
        # Parse dates
        year1, month1, day1 = map(int, date1.split('-'))
        year2, month2, day2 = map(int, date2.split('-'))
        
        # Validate dates
        datetime(year1, month1, day1)
        datetime(year2, month2, day2)
        
    except ValueError as e:
        logger.error(f"Invalid date format: {e}")
        raise ValueError("Invalid date format")
    
    # Generate background
    if use_starmap:
        try:
            # Choose date for starmap
            chosen_date = date1 if starmap_date == 'date1' else date2
            when = f"{chosen_date} 00:00"  # Use midnight for starmap
            
            # Generate star map background
            starmap_filename = generate_star_background(location, when)
            wallpaper = PIL.Image.open(starmap_filename).convert('RGB')
            
        except StarMapError as e:
            logger.warning(f"Star map generation failed, using default background: {e}")
            # Fallback to default background
            default_bg = os.path.join(STATIC_DIR, "default_background.png")
            if os.path.exists(default_bg):
                wallpaper = PIL.Image.open(default_bg).convert('RGB')
            else:
                # Create a simple gradient background as fallback
                wallpaper = PIL.Image.new('RGB', WALLPAPER_SIZE, (15, 15, 35))
                
    else:
        # Use default background or create gradient
        default_bg = os.path.join(STATIC_DIR, "default_background.png")
        if os.path.exists(default_bg):
            wallpaper = PIL.Image.open(default_bg).convert('RGB')
        else:
            # Create a simple gradient background
            wallpaper = PIL.Image.new('RGB', WALLPAPER_SIZE, (15, 15, 35))
    
    wallpaper = wallpaper.resize(WALLPAPER_SIZE, PIL.Image.Resampling.LANCZOS)
    
    # Apply background blur if requested
    if background_blur > 0:
        wallpaper = wallpaper.filter(ImageFilter.GaussianBlur(radius=background_blur))
    
    # Get moon data
    try:
        img_url1, phase1, illumination1 = get_moon_image_url_and_phase(year1, month1, day1)
        img_url2, phase2, illumination2 = get_moon_image_url_and_phase(year2, month2, day2)
    except MoonPhaseError as e:
        logger.error(f"Moon phase error: {e}")
        raise
    
    # Download and process moon images
    try:
        image1 = download_image(img_url1)
        image2 = download_image(img_url2)
        
        # Enhance and resize moon images
        image1 = enhance_moon_image(image1).resize(MOON_IMAGE_SIZE, PIL.Image.Resampling.LANCZOS)
        image2 = enhance_moon_image(image2).resize(MOON_IMAGE_SIZE, PIL.Image.Resampling.LANCZOS)
        
        # Create circular masks for moon images
        mask = PIL.Image.new('L', MOON_IMAGE_SIZE, 0)
        mask_draw = ImageDraw.Draw(mask)
        mask_draw.ellipse((0, 0) + MOON_IMAGE_SIZE, fill=255)
        
        # Apply masks
        image1.putalpha(mask)
        image2.putalpha(mask)
        
        # Paste moon images with better positioning
        wallpaper = wallpaper.convert('RGBA')
        wallpaper.paste(image1, (50, 100), image1)
        wallpaper.paste(image2, (280, 1050), image2)
        
        # Add text if requested
        if include_text:
            try:
                # Try to load custom font, fallback to default
                font_path = "arial.ttf"
                if os.path.exists(font_path):
                    font = ImageFont.truetype(font_path, DEFAULT_FONT_SIZE)
                else:
                    font = ImageFont.load_default()
                
                # Add phase information
                text1 = f"{date1}\n{phase1}\n{illumination1:.1f}%"
                text2 = f"{date2}\n{phase2}\n{illumination2:.1f}%"
                
                wallpaper = create_neon_text(wallpaper, text1, (50, 900), font)
                wallpaper = create_neon_text(wallpaper, text2, (280, 1850), font)
                
                # Add location info if starmap is used
                if use_starmap:
                    location_text = f"Sky view from: {location}"
                    wallpaper = create_neon_text(wallpaper, location_text, (50, 50), font)
                
            except Exception as e:
                logger.warning(f"Error adding text: {e}")
        
        # Ensure output directory exists
        os.makedirs(STATIC_DIR, exist_ok=True)
        
        # Generate unique filename
        starmap_suffix = f"-starmap-{starmap_date}" if use_starmap else ""
        content_hash = hashlib.md5(f"{date1}-{date2}-{include_text}-{use_starmap}-{starmap_date}-{location}".encode()).hexdigest()[:8]
        wallpaper_filename = f"{STATIC_DIR}/{date1}-{date2}-{content_hash}{starmap_suffix}-moon_wallpaper.png"
        
        # Save with optimization
        wallpaper_rgb = wallpaper.convert('RGB')
        wallpaper_rgb.save(wallpaper_filename, 'PNG', optimize=True)
        
        logger.info(f"Wallpaper created successfully: {wallpaper_filename}")
        return wallpaper_filename
        
    except Exception as e:
        logger.error(f"Error creating wallpaper: {e}")
        raise

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/generate', methods=['POST'])
def generate():
    try:
        data = request.get_json() if request.is_json else request.form
        date1 = data.get('date1')
        date2 = data.get('date2')
        include_text = data.get('include_text', True)
        background_blur = int(data.get('background_blur', 0))
        use_starmap = data.get('use_starmap', False)
        starmap_date = data.get('starmap_date', 'date1')
        location = data.get('location', DEFAULT_LOCATION)
        
        if not date1 or not date2:
            return jsonify({'error': 'Both dates are required'}), 400
        
        wallpaper_path = create_wallpaper(
            date1, date2, include_text, background_blur, 
            use_starmap, starmap_date, location
        )
        
        return jsonify({
            'success': True,
            'wallpaper_path': wallpaper_path,
            'filename': os.path.basename(wallpaper_path)
        })
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except (MoonPhaseError, StarMapError) as e:
        return jsonify({'error': str(e)}), 503
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/download/<filename>')
def download(filename):
    try:
        # Validate filename to prevent directory traversal
        if not re.match(r'^[\w\-. ]+$', filename):
            return jsonify({'error': 'Invalid filename'}), 400
        
        file_path = os.path.join(STATIC_DIR, filename)
        if not os.path.exists(file_path):
            return jsonify({'error': 'File not found'}), 404
        
        return send_file(file_path, as_attachment=True)
    
    except Exception as e:
        logger.error(f"Download error: {e}")
        return jsonify({'error': 'Download failed'}), 500

@app.route('/health')
def health():
    return jsonify({'status': 'healthy', 'timestamp': datetime.now().isoformat()})

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
