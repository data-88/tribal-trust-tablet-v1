"""
Display Manager for Tribal Trust Ledger
Handles the e-ink display showing power reliability, delivery trust, currency rates, and GPS directions.
"""

import asyncio
import math
from datetime import datetime
from typing import Dict, Any, Optional, Tuple
from PIL import Image, ImageDraw, ImageFont
import os

from loguru import logger
from src.core.config_manager import ConfigManager
from src.core.data_manager import DataManager


class DisplayManager:
    """Manages the e-ink display for the Tribal Trust Ledger."""
    
    def __init__(self, config: ConfigManager):
        """
        Initialize the display manager.
        
        Args:
            config: Configuration manager instance
        """
        self.config = config
        self.display = None
        self.display_config = config.get_section('hardware').get('eink_display', {})
        self.display_config.update(config.get_section('display', {}))
        
        # Initialize display
        self._initialize_display()
        
        # Font setup
        self.fonts = {}
        self._setup_fonts()
        
        logger.info("Display Manager initialized")
    
    def _initialize_display(self):
        """Initialize the e-ink display hardware."""
        try:
            display_type = self.display_config.get('type', 'epd4in2')
            
            if display_type == 'epd4in2':
                # Import and initialize 4.2 inch e-ink display
                try:
                    from epd4in2 import EPD
                    self.display = EPD()
                    self.display.init()
                    logger.info("4.2 inch e-ink display initialized")
                except ImportError:
                    logger.warning("epd4in2 library not available, using simulation mode")
                    self.display = None
            
            elif display_type == 'epd2in13':
                # Import and initialize 2.13 inch e-ink display
                try:
                    from epd2in13 import EPD
                    self.display = EPD()
                    self.display.init()
                    logger.info("2.13 inch e-ink display initialized")
                except ImportError:
                    logger.warning("epd2in13 library not available, using simulation mode")
                    self.display = None
            
            elif display_type == 'epd7in5':
                # Import and initialize 7.5 inch e-ink display
                try:
                    from epd7in5 import EPD
                    self.display = EPD()
                    self.display.init()
                    logger.info("7.5 inch e-ink display initialized")
                except ImportError:
                    logger.warning("epd7in5 library not available, using simulation mode")
                    self.display = None
            
            else:
                logger.warning(f"Unknown display type: {display_type}, using simulation mode")
                self.display = None
                
        except Exception as e:
            logger.error(f"Failed to initialize display: {e}")
            self.display = None
    
    def _setup_fonts(self):
        """Setup fonts for different text sizes."""
        try:
            # Try to use system fonts
            font_paths = [
                '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
                '/System/Library/Fonts/Helvetica.ttc',
                'C:/Windows/Fonts/arial.ttf',
                '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'
            ]
            
            font_found = False
            for font_path in font_paths:
                if os.path.exists(font_path):
                    try:
                        self.fonts['large'] = ImageFont.truetype(font_path, self.display_config.get('font_size_large', 48))
                        self.fonts['medium'] = ImageFont.truetype(font_path, self.display_config.get('font_size_medium', 32))
                        self.fonts['small'] = ImageFont.truetype(font_path, self.display_config.get('font_size_small', 24))
                        self.fonts['tiny'] = ImageFont.truetype(font_path, self.display_config.get('font_size_tiny', 16))
                        font_found = True
                        logger.info(f"Fonts loaded from {font_path}")
                        break
                    except Exception as e:
                        logger.warning(f"Failed to load font from {font_path}: {e}")
                        continue
            
            if not font_found:
                # Use default PIL fonts
                self.fonts['large'] = ImageFont.load_default()
                self.fonts['medium'] = ImageFont.load_default()
                self.fonts['small'] = ImageFont.load_default()
                self.fonts['tiny'] = ImageFont.load_default()
                logger.warning("Using default PIL fonts")
                
        except Exception as e:
            logger.error(f"Failed to setup fonts: {e}")
            # Fallback to default fonts
            self.fonts['large'] = ImageFont.load_default()
            self.fonts['medium'] = ImageFont.load_default()
            self.fonts['small'] = ImageFont.load_default()
            self.fonts['tiny'] = ImageFont.load_default()
    
    async def start(self):
        """Start the display manager."""
        logger.info("Starting Display Manager...")
        
        # Show initial screen
        await self.show_startup_screen()
        
        logger.info("Display Manager started successfully")
    
    async def shutdown(self):
        """Shutdown the display manager."""
        logger.info("Shutting down Display Manager...")
        
        if self.display:
            try:
                self.display.sleep()
                logger.info("Display put to sleep")
            except Exception as e:
                logger.error(f"Failed to put display to sleep: {e}")
    
    async def show_startup_screen(self):
        """Show the startup screen."""
        try:
            # Create startup image
            image = self._create_startup_image()
            
            # Display the image
            await self._display_image(image)
            
            logger.info("Startup screen displayed")
            
        except Exception as e:
            logger.error(f"Failed to show startup screen: {e}")
    
    def _create_startup_image(self) -> Image.Image:
        """Create the startup screen image."""
        width = self.display_config.get('width', 400)
        height = self.display_config.get('height', 300)
        
        # Create white background
        image = Image.new('1', (width, height), 255)
        draw = ImageDraw.Draw(image)
        
        # Draw title
        title = "TRIBAL TRUST LEDGER"
        title_font = self.fonts['large']
        title_bbox = draw.textbbox((0, 0), title, font=title_font)
        title_width = title_bbox[2] - title_bbox[0]
        title_x = (width - title_width) // 2
        title_y = 50
        
        draw.text((title_x, title_y), title, font=title_font, fill=0)
        
        # Draw subtitle
        subtitle = "Oracle System"
        subtitle_font = self.fonts['medium']
        subtitle_bbox = draw.textbbox((0, 0), subtitle, font=subtitle_font)
        subtitle_width = subtitle_bbox[2] - subtitle_bbox[0]
        subtitle_x = (width - subtitle_width) // 2
        subtitle_y = title_y + 80
        
        draw.text((subtitle_x, subtitle_y), subtitle, font=subtitle_font, fill=0)
        
        # Draw status
        status = "Initializing..."
        status_font = self.fonts['small']
        status_bbox = draw.textbbox((0, 0), status, font=status_font)
        status_width = status_bbox[2] - status_bbox[0]
        status_x = (width - status_width) // 2
        status_y = subtitle_y + 60
        
        draw.text((status_x, status_y), status, font=status_font, fill=0)
        
        return image
    
    async def update_main_display(self, data_manager: DataManager):
        """Update the main display with current data."""
        try:
            # Create main display image
            image = self._create_main_display_image(data_manager)
            
            # Display the image
            await self._display_image(image)
            
            logger.info("Main display updated")
            
        except Exception as e:
            logger.error(f"Failed to update main display: {e}")
    
    def _create_main_display_image(self, data_manager: DataManager) -> Image.Image:
        """Create the main display image showing the three key numbers."""
        width = self.display_config.get('width', 400)
        height = self.display_config.get('height', 300)
        
        # Create white background
        image = Image.new('1', (width, height), 255)
        draw = ImageDraw.Draw(image)
        
        # Get current data
        power_data = data_manager.get_power_reliability()
        delivery_data = data_manager.get_delivery_trust()
        currency_data = data_manager.get_currency_rates()
        gps_data = data_manager.get_gps_tags()
        telegram_data = data_manager.get_telegram_mood()
        
        # Draw title
        title = "TRIBAL TRUST LEDGER"
        title_font = self.fonts['medium']
        title_bbox = draw.textbbox((0, 0), title, font=title_font)
        title_width = title_bbox[2] - title_bbox[0]
        title_x = (width - title_width) // 2
        title_y = 20
        
        draw.text((title_x, title_y), title, font=title_font, fill=0)
        
        # Draw timestamp
        timestamp = datetime.now().strftime("%H:%M:%S")
        timestamp_font = self.fonts['tiny']
        timestamp_bbox = draw.textbbox((0, 0), timestamp, font=timestamp_font)
        timestamp_width = timestamp_bbox[2] - timestamp_bbox[0]
        timestamp_x = width - timestamp_width - 10
        timestamp_y = 10
        
        draw.text((timestamp_x, timestamp_y), timestamp, font=timestamp_font, fill=0)
        
        # Draw the three main numbers
        y_start = 80
        spacing = 60
        
        # 1. Power Reliability
        if power_data:
            power_text = f"Power: {power_data.reliability_percentage:.1f}%"
            power_font = self.fonts['large']
            power_bbox = draw.textbbox((0, 0), power_text, font=power_font)
            power_width = power_bbox[2] - power_bbox[0]
            power_x = (width - power_width) // 2
            power_y = y_start
            
            draw.text((power_x, power_y), power_text, font=power_font, fill=0)
        else:
            power_text = "Power: --"
            power_font = self.fonts['large']
            power_bbox = draw.textbbox((0, 0), power_text, font=power_font)
            power_width = power_bbox[2] - power_bbox[0]
            power_x = (width - power_width) // 2
            power_y = y_start
            
            draw.text((power_x, power_y), power_text, font=power_font, fill=0)
        
        # 2. Delivery Trust
        if delivery_data:
            delivery_text = f"Trust: {delivery_data.last_100_score:.1f}%"
            delivery_font = self.fonts['large']
            delivery_bbox = draw.textbbox((0, 0), delivery_text, font=delivery_font)
            delivery_width = delivery_bbox[2] - delivery_bbox[0]
            delivery_x = (width - delivery_width) // 2
            delivery_y = y_start + spacing
            
            draw.text((delivery_x, delivery_y), delivery_text, font=delivery_font, fill=0)
        else:
            delivery_text = "Trust: --"
            delivery_font = self.fonts['large']
            delivery_bbox = draw.textbbox((0, 0), delivery_text, font=delivery_font)
            delivery_width = delivery_bbox[2] - delivery_bbox[0]
            delivery_x = (width - delivery_width) // 2
            delivery_y = y_start + spacing
            
            draw.text((delivery_x, delivery_y), delivery_text, font=delivery_font, fill=0)
        
        # 3. Currency Pulse
        if currency_data:
            currency_text = f"USD-ZAR: {currency_data.usd_zar_rate:.2f}"
            currency_font = self.fonts['large']
            currency_bbox = draw.textbbox((0, 0), currency_text, font=currency_font)
            currency_width = currency_bbox[2] - currency_bbox[0]
            currency_x = (width - currency_width) // 2
            currency_y = y_start + spacing * 2
            
            draw.text((currency_x, currency_y), currency_text, font=currency_font, fill=0)
            
            # Add BTC-ZAR below
            btc_text = f"BTC-ZAR: {currency_data.btc_zar_rate:,.0f}"
            btc_font = self.fonts['small']
            btc_bbox = draw.textbbox((0, 0), btc_text, font=btc_font)
            btc_width = btc_bbox[2] - btc_bbox[0]
            btc_x = (width - btc_width) // 2
            btc_y = currency_y + 40
            
            draw.text((btc_x, btc_y), btc_text, font=btc_font, fill=0)
        else:
            currency_text = "USD-ZAR: --"
            currency_font = self.fonts['large']
            currency_bbox = draw.textbbox((0, 0), currency_text, font=currency_font)
            currency_width = currency_bbox[2] - currency_bbox[0]
            currency_x = (width - currency_width) // 2
            currency_y = y_start + spacing * 2
            
            draw.text((currency_x, currency_y), currency_text, font=currency_font, fill=0)
        
        # Draw GPS direction window (right side)
        await self._draw_gps_direction_window(draw, gps_data, width, height)
        
        # Draw Telegram mood (bottom)
        if telegram_data:
            mood_text = f"Mood: {telegram_data.mood_string}"
            mood_font = self.fonts['small']
            mood_bbox = draw.textbbox((0, 0), mood_text, font=mood_font)
            mood_width = mood_bbox[2] - mood_bbox[0]
            mood_x = (width - mood_width) // 2
            mood_y = height - 30
            
            draw.text((mood_x, mood_y), mood_text, font=mood_font, fill=0)
        
        return image
    
    async def _draw_gps_direction_window(self, draw: ImageDraw.Draw, gps_data: Dict[str, Any], width: int, height: int):
        """Draw the GPS direction window showing Bernie and Gad locations."""
        # GPS window dimensions
        window_width = 120
        window_height = 120
        window_x = width - window_width - 10
        window_y = 80
        
        # Draw window border
        draw.rectangle([window_x, window_y, window_x + window_width, window_y + window_height], outline=0, width=2)
        
        # Draw window title
        title = "GPS"
        title_font = self.fonts['tiny']
        title_bbox = draw.textbbox((0, 0), title, font=title_font)
        title_width = title_bbox[2] - title_bbox[0]
        title_x = window_x + (window_width - title_width) // 2
        title_y = window_y + 5
        
        draw.text((title_x, title_y), title, font=title_font, fill=0)
        
        # Draw Bernie and Gad indicators
        bernie_config = self.config.get_section('gps', {})
        bernie_id = bernie_config.get('bernie_tag_id', 'BERNIE_001')
        gad_id = bernie_config.get('gad_tag_id', 'GAD_001')
        
        # Bernie indicator (top left of GPS window)
        if bernie_id in gps_data:
            bernie_data = gps_data[bernie_id]
            bernie_x = window_x + 20
            bernie_y = window_y + 25
            
            # Draw Bernie dot
            draw.ellipse([bernie_x-3, bernie_y-3, bernie_x+3, bernie_y+3], fill=0)
            
            # Draw Bernie label
            bernie_label = "B"
            label_font = self.fonts['tiny']
            draw.text((bernie_x + 8, bernie_y - 5), bernie_label, font=label_font, fill=0)
            
            # Draw direction arrow if we have heading
            if bernie_data.heading is not None:
                await self._draw_direction_arrow(draw, bernie_x, bernie_y, bernie_data.heading, 15)
        else:
            # Show Bernie as unavailable
            bernie_x = window_x + 20
            bernie_y = window_y + 25
            draw.text((bernie_x, bernie_y), "B: --", font=self.fonts['tiny'], fill=0)
        
        # Gad indicator (bottom right of GPS window)
        if gad_id in gps_data:
            gad_data = gps_data[gad_id]
            gad_x = window_x + window_width - 20
            gad_y = window_y + window_height - 25
            
            # Draw Gad dot
            draw.ellipse([gad_x-3, gad_y-3, gad_x+3, gad_y+3], fill=0)
            
            # Draw Gad label
            gad_label = "G"
            label_font = self.fonts['tiny']
            draw.text((gad_x - 15, gad_y - 5), gad_label, font=label_font, fill=0)
            
            # Draw direction arrow if we have heading
            if gad_data.heading is not None:
                await self._draw_direction_arrow(draw, gad_x, gad_y, gad_data.heading, 15)
        else:
            # Show Gad as unavailable
            gad_x = window_x + window_width - 20
            gad_y = window_y + window_height - 25
            draw.text((gad_x - 20, gad_y), "G: --", font=self.fonts['tiny'], fill=0)
    
    async def _draw_direction_arrow(self, draw: ImageDraw.Draw, x: int, y: int, heading: float, length: int):
        """Draw a direction arrow at the given position and heading."""
        # Convert heading from degrees to radians
        heading_rad = math.radians(heading)
        
        # Calculate arrow end point
        end_x = x + int(length * math.sin(heading_rad))
        end_y = y - int(length * math.cos(heading_rad))
        
        # Draw arrow line
        draw.line([x, y, end_x, end_y], fill=0, width=2)
        
        # Draw arrowhead
        arrow_length = 5
        arrow_angle = math.pi / 6  # 30 degrees
        
        # Left arrowhead
        left_angle = heading_rad + math.pi - arrow_angle
        left_x = end_x + int(arrow_length * math.cos(left_angle))
        left_y = end_y + int(arrow_length * math.sin(left_angle))
        draw.line([end_x, end_y, left_x, left_y], fill=0, width=2)
        
        # Right arrowhead
        right_angle = heading_rad + math.pi + arrow_angle
        right_x = end_x + int(arrow_length * math.cos(right_angle))
        right_y = end_y + int(arrow_length * math.sin(right_angle))
        draw.line([end_x, end_y, right_x, right_y], fill=0, width=2)
    
    async def show_emergency_screen(self, message: str):
        """Show emergency screen with error message."""
        try:
            # Create emergency image
            image = self._create_emergency_image(message)
            
            # Display the image
            await self._display_image(image)
            
            logger.info(f"Emergency screen displayed: {message}")
            
        except Exception as e:
            logger.error(f"Failed to show emergency screen: {e}")
    
    def _create_emergency_image(self, message: str) -> Image.Image:
        """Create emergency screen image."""
        width = self.display_config.get('width', 400)
        height = self.display_config.get('height', 300)
        
        # Create white background
        image = Image.new('1', (width, height), 255)
        draw = ImageDraw.Draw(image)
        
        # Draw emergency title
        title = "EMERGENCY MODE"
        title_font = self.fonts['large']
        title_bbox = draw.textbbox((0, 0), title, font=title_font)
        title_width = title_bbox[2] - title_bbox[0]
        title_x = (width - title_width) // 2
        title_y = 80
        
        draw.text((title_x, title_y), title, font=title_font, fill=0)
        
        # Draw message
        message_font = self.fonts['medium']
        message_bbox = draw.textbbox((0, 0), message, font=message_font)
        message_width = message_bbox[2] - message_bbox[0]
        message_x = (width - message_width) // 2
        message_y = title_y + 80
        
        draw.text((message_x, message_y), message, font=message_font, fill=0)
        
        # Draw timestamp
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        timestamp_font = self.fonts['small']
        timestamp_bbox = draw.textbbox((0, 0), timestamp, font=timestamp_font)
        timestamp_width = timestamp_bbox[2] - timestamp_bbox[0]
        timestamp_x = (width - timestamp_width) // 2
        timestamp_y = message_y + 60
        
        draw.text((timestamp_x, timestamp_y), timestamp, font=timestamp_font, fill=0)
        
        return image
    
    async def show_last_known_good(self):
        """Show last known good data screen."""
        try:
            # Create last known good image
            image = self._create_last_known_good_image()
            
            # Display the image
            await self._display_image(image)
            
            logger.info("Last known good screen displayed")
            
        except Exception as e:
            logger.error(f"Failed to show last known good screen: {e}")
    
    def _create_last_known_good_image(self) -> Image.Image:
        """Create last known good data screen image."""
        width = self.display_config.get('width', 400)
        height = self.display_config.get('height', 300)
        
        # Create white background
        image = Image.new('1', (width, height), 255)
        draw = ImageDraw.Draw(image)
        
        # Draw title
        title = "LAST KNOWN GOOD"
        title_font = self.fonts['large']
        title_bbox = draw.textbbox((0, 0), title, font=title_font)
        title_width = title_bbox[2] - title_bbox[0]
        title_x = (width - title_width) // 2
        title_y = 50
        
        draw.text((title_x, title_y), title, font=title_font, fill=0)
        
        # Draw subtitle
        subtitle = "Data frozen at:"
        subtitle_font = self.fonts['medium']
        subtitle_bbox = draw.textbbox((0, 0), subtitle, font=subtitle_font)
        subtitle_width = subtitle_bbox[2] - subtitle_bbox[0]
        subtitle_x = (width - subtitle_width) // 2
        subtitle_y = title_y + 80
        
        draw.text((subtitle_x, subtitle_y), subtitle, font=subtitle_font, fill=0)
        
        # Draw timestamp
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        timestamp_font = self.fonts['medium']
        timestamp_bbox = draw.textbbox((0, 0), timestamp, font=timestamp_font)
        timestamp_width = timestamp_bbox[2] - timestamp_bbox[0]
        timestamp_x = (width - timestamp_width) // 2
        timestamp_y = subtitle_y + 60
        
        draw.text((timestamp_x, timestamp_y), timestamp, font=timestamp_font, fill=0)
        
        # Draw warning
        warning = "System compromised - contact administrator"
        warning_font = self.fonts['small']
        warning_bbox = draw.textbbox((0, 0), warning, font=warning_font)
        warning_width = warning_bbox[2] - warning_bbox[0]
        warning_x = (width - warning_width) // 2
        warning_y = timestamp_y + 80
        
        draw.text((warning_x, warning_y), warning, font=warning_font, fill=0)
        
        return image
    
    async def _display_image(self, image: Image.Image):
        """Display the image on the e-ink display."""
        if not self.display:
            logger.warning("No display available, skipping image display")
            return
        
        try:
            # Convert image to display format if needed
            if image.mode != '1':
                image = image.convert('1')
            
            # Display the image
            self.display.display(self.display.getbuffer(image))
            
        except Exception as e:
            logger.error(f"Failed to display image: {e}")
    
    def get_display_info(self) -> Dict[str, Any]:
        """Get display information."""
        return {
            'type': self.display_config.get('type'),
            'width': self.display_config.get('width'),
            'height': self.display_config.get('height'),
            'available': self.display is not None,
            'fonts_loaded': len(self.fonts) > 0
        } 