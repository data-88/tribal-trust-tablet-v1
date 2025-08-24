"""
Data Manager for Tribal Trust Ledger
Collects and manages data from various sources including power, delivery, currency, GPS, and Telegram.
"""

import asyncio
import time
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, asdict
import json

import requests
import yfinance as yf
import ccxt
from loguru import logger

from src.core.config_manager import ConfigManager


@dataclass
class PowerReliabilityData:
    """Power reliability data structure."""
    timestamp: datetime
    reliability_percentage: float
    uptime_hours: float
    last_outage: Optional[datetime]
    source: str


@dataclass
class DeliveryTrustData:
    """Delivery trust data structure."""
    timestamp: datetime
    trust_score: float
    total_deliveries: int
    successful_deliveries: int
    failed_deliveries: int
    last_100_score: float
    source: str


@dataclass
class CurrencyData:
    """Currency exchange rate data structure."""
    timestamp: datetime
    usd_zar_rate: float
    btc_zar_rate: float
    usd_zar_change_24h: float
    btc_zar_change_24h: float
    source: str


@dataclass
class GPSLocationData:
    """GPS location data structure."""
    timestamp: datetime
    tag_id: str
    latitude: float
    longitude: float
    altitude: Optional[float]
    speed: Optional[float]
    heading: Optional[float]
    source: str


@dataclass
class TelegramMoodData:
    """Telegram mood data structure."""
    timestamp: datetime
    mood_string: str
    emojis: List[str]
    message_count: int
    source: str


class DataManager:
    """Manages data collection from various sources for the Tribal Trust Ledger."""
    
    def __init__(self, config: ConfigManager):
        """
        Initialize the data manager.
        
        Args:
            config: Configuration manager instance
        """
        self.config = config
        self.data_cache = {}
        self.last_update = {}
        self.update_intervals = {}
        
        # Initialize data sources
        self._setup_data_sources()
        
        # Initialize data cache
        self._initialize_cache()
        
        logger.info("Data Manager initialized")
    
    def _setup_data_sources(self):
        """Setup data source configurations."""
        # Power reliability
        power_config = self.config.get_section('data_sources').get('power_reliability', {})
        self.update_intervals['power_reliability'] = power_config.get('update_interval', 60)
        
        # Delivery trust
        delivery_config = self.config.get_section('data_sources').get('delivery_trust', {})
        self.update_intervals['delivery_trust'] = delivery_config.get('update_interval', 300)
        
        # Currency rates
        currency_config = self.config.get_section('data_sources').get('currency_rates', {})
        self.update_intervals['currency_rates'] = currency_config.get('update_interval', 300)
        
        # GPS tags
        gps_config = self.config.get_section('gps', {})
        self.update_intervals['gps_tags'] = gps_config.get('update_interval', 300)
        
        # Telegram mood
        telegram_config = self.config.get_section('data_sources').get('telegram_mood', {})
        self.update_intervals['telegram_mood'] = telegram_config.get('update_interval', 60)
    
    def _initialize_cache(self):
        """Initialize data cache with empty structures."""
        self.data_cache = {
            'power_reliability': None,
            'delivery_trust': None,
            'currency_rates': None,
            'gps_tags': {},
            'telegram_mood': None
        }
        
        self.last_update = {
            'power_reliability': None,
            'delivery_trust': None,
            'currency_rates': None,
            'gps_tags': {},
            'telegram_mood': None
        }
    
    async def start(self):
        """Start the data manager."""
        logger.info("Starting Data Manager...")
        
        # Perform initial data collection
        await self._collect_all_data()
        
        logger.info("Data Manager started successfully")
    
    async def shutdown(self):
        """Shutdown the data manager."""
        logger.info("Shutting down Data Manager...")
    
    async def _collect_all_data(self):
        """Collect data from all sources."""
        tasks = [
            self._collect_power_reliability(),
            self._collect_delivery_trust(),
            self._collect_currency_rates(),
            self._collect_gps_tags(),
            self._collect_telegram_mood()
        ]
        
        await asyncio.gather(*tasks, return_exceptions=True)
    
    async def _collect_power_reliability(self) -> Optional[PowerReliabilityData]:
        """Collect power reliability data."""
        try:
            config = self.config.get_section('data_sources').get('power_reliability', {})
            source = config.get('source', 'local_monitoring')
            
            if source == 'local_monitoring':
                data = await self._collect_local_power_data()
            else:
                data = await self._collect_remote_power_data(config)
            
            if data:
                self.data_cache['power_reliability'] = data
                self.last_update['power_reliability'] = datetime.now()
                logger.info(f"Power reliability updated: {data.reliability_percentage}%")
            
            return data
            
        except Exception as e:
            logger.error(f"Failed to collect power reliability data: {e}")
            return None
    
    async def _collect_local_power_data(self) -> PowerReliabilityData:
        """Collect power data from local monitoring (simulated for now)."""
        # This would integrate with actual power monitoring hardware
        # For now, simulate data based on system uptime
        
        import psutil
        
        # Simulate power reliability based on system uptime
        uptime_seconds = time.time() - psutil.boot_time()
        uptime_hours = uptime_seconds / 3600
        
        # Simulate 99.5% reliability with occasional outages
        base_reliability = 99.5
        # Add some realistic variation
        variation = (time.time() % 86400) / 86400 * 0.5  # Daily variation
        reliability = base_reliability + variation
        
        return PowerReliabilityData(
            timestamp=datetime.now(),
            reliability_percentage=reliability,
            uptime_hours=uptime_hours,
            last_outage=None,  # Would track actual outages
            source='local_monitoring'
        )
    
    async def _collect_remote_power_data(self, config: Dict[str, Any]) -> Optional[PowerReliabilityData]:
        """Collect power data from remote API."""
        try:
            api_url = config.get('api_url')
            api_key = config.get('api_key')
            
            if not api_url or not api_key:
                logger.warning("Missing power monitoring API configuration")
                return None
            
            headers = {'Authorization': f'Bearer {api_key}'}
            response = await asyncio.get_event_loop().run_in_executor(
                None, lambda: requests.get(api_url, headers=headers, timeout=10)
            )
            
            if response.status_code == 200:
                data = response.json()
                return PowerReliabilityData(
                    timestamp=datetime.now(),
                    reliability_percentage=data.get('reliability', 0.0),
                    uptime_hours=data.get('uptime_hours', 0.0),
                    last_outage=datetime.fromisoformat(data.get('last_outage')) if data.get('last_outage') else None,
                    source='remote_api'
                )
            
        except Exception as e:
            logger.error(f"Failed to collect remote power data: {e}")
        
        return None
    
    async def _collect_delivery_trust(self) -> Optional[DeliveryTrustData]:
        """Collect delivery trust data."""
        try:
            config = self.config.get_section('data_sources').get('delivery_trust', {})
            source = config.get('source', 'delivery_api')
            
            if source == 'delivery_api':
                data = await self._collect_remote_delivery_data(config)
            else:
                data = await self._collect_simulated_delivery_data()
            
            if data:
                self.data_cache['delivery_trust'] = data
                self.last_update['delivery_trust'] = datetime.now()
                logger.info(f"Delivery trust updated: {data.trust_score}")
            
            return data
            
        except Exception as e:
            logger.error(f"Failed to collect delivery trust data: {e}")
            return None
    
    async def _collect_remote_delivery_data(self, config: Dict[str, Any]) -> Optional[DeliveryTrustData]:
        """Collect delivery data from remote API."""
        try:
            api_url = config.get('api_url')
            api_key = config.get('api_key')
            
            if not api_url or not api_key:
                logger.warning("Missing delivery API configuration")
                return None
            
            headers = {'Authorization': f'Bearer {api_key}'}
            response = await asyncio.get_event_loop().run_in_executor(
                None, lambda: requests.get(api_url, headers=headers, timeout=10)
            )
            
            if response.status_code == 200:
                data = response.json()
                return DeliveryTrustData(
                    timestamp=datetime.now(),
                    trust_score=data.get('trust_score', 0.0),
                    total_deliveries=data.get('total_deliveries', 0),
                    successful_deliveries=data.get('successful_deliveries', 0),
                    failed_deliveries=data.get('failed_deliveries', 0),
                    last_100_score=data.get('last_100_score', 0.0),
                    source='remote_api'
                )
            
        except Exception as e:
            logger.error(f"Failed to collect remote delivery data: {e}")
        
        return None
    
    async def _collect_simulated_delivery_data(self) -> DeliveryTrustData:
        """Collect simulated delivery data for testing."""
        # Simulate delivery trust data
        import random
        
        total_deliveries = random.randint(1000, 5000)
        success_rate = random.uniform(0.85, 0.98)
        successful_deliveries = int(total_deliveries * success_rate)
        failed_deliveries = total_deliveries - successful_deliveries
        
        # Last 100 deliveries might have different success rate
        last_100_success_rate = success_rate + random.uniform(-0.05, 0.05)
        last_100_score = max(0.0, min(1.0, last_100_success_rate)) * 100
        
        return DeliveryTrustData(
            timestamp=datetime.now(),
            trust_score=success_rate * 100,
            total_deliveries=total_deliveries,
            successful_deliveries=successful_deliveries,
            failed_deliveries=failed_deliveries,
            last_100_score=last_100_score,
            source='simulated'
        )
    
    async def _collect_currency_rates(self) -> Optional[CurrencyData]:
        """Collect currency exchange rates."""
        try:
            config = self.config.get_section('data_sources').get('currency_rates', {})
            
            # Collect USD-ZAR rate
            usd_zar_rate = await self._get_usd_zar_rate(config)
            
            # Collect BTC-ZAR rate
            btc_zar_rate = await self._get_btc_zar_rate(config)
            
            if usd_zar_rate and btc_zar_rate:
                data = CurrencyData(
                    timestamp=datetime.now(),
                    usd_zar_rate=usd_zar_rate['rate'],
                    btc_zar_rate=btc_zar_rate['rate'],
                    usd_zar_change_24h=usd_zar_rate.get('change_24h', 0.0),
                    btc_zar_change_24h=btc_zar_rate.get('change_24h', 0.0),
                    source='mixed'
                )
                
                self.data_cache['currency_rates'] = data
                self.last_update['currency_rates'] = datetime.now()
                logger.info(f"Currency rates updated: USD-ZAR {data.usd_zar_rate}, BTC-ZAR {data.btc_zar_rate}")
                
                return data
            
        except Exception as e:
            logger.error(f"Failed to collect currency rates: {e}")
        
        return None
    
    async def _get_usd_zar_rate(self, config: Dict[str, Any]) -> Optional[Dict[str, float]]:
        """Get USD-ZAR exchange rate."""
        try:
            source = config.get('usd_zar_source', 'yfinance')
            
            if source == 'yfinance':
                # Use Yahoo Finance
                ticker = yf.Ticker("USDZAR=X")
                info = await asyncio.get_event_loop().run_in_executor(
                    None, lambda: ticker.info
                )
                
                if info and 'regularMarketPrice' in info:
                    current_rate = info['regularMarketPrice']
                    previous_close = info.get('regularMarketPreviousClose', current_rate)
                    change_24h = ((current_rate - previous_close) / previous_close) * 100
                    
                    return {
                        'rate': current_rate,
                        'change_24h': change_24h
                    }
            
        except Exception as e:
            logger.error(f"Failed to get USD-ZAR rate: {e}")
        
        return None
    
    async def _get_btc_zar_rate(self, config: Dict[str, Any]) -> Optional[Dict[str, float]]:
        """Get BTC-ZAR exchange rate."""
        try:
            source = config.get('btc_zar_source', 'ccxt')
            
            if source == 'ccxt':
                # Use CCXT to get BTC-ZAR rate
                exchange = ccxt.luno()
                ticker = await asyncio.get_event_loop().run_in_executor(
                    None, lambda: exchange.fetch_ticker('BTC/ZAR')
                )
                
                if ticker and 'last' in ticker:
                    current_rate = ticker['last']
                    change_24h = ticker.get('percentage', 0.0)
                    
                    return {
                        'rate': current_rate,
                        'change_24h': change_24h
                    }
            
        except Exception as e:
            logger.error(f"Failed to get BTC-ZAR rate: {e}")
        
        return None
    
    async def _collect_gps_tags(self) -> Dict[str, GPSLocationData]:
        """Collect GPS location data for Bernie and Gad tags."""
        try:
            config = self.config.get_section('gps', {})
            bernie_id = config.get('bernie_tag_id', 'BERNIE_001')
            gad_id = config.get('gad_tag_id', 'GAD_001')
            
            # Collect data for both tags
            bernie_data = await self._get_gps_tag_location(bernie_id, config)
            gad_data = await self._get_gps_tag_location(gad_id, config)
            
            gps_data = {}
            if bernie_data:
                gps_data[bernie_id] = bernie_data
                self.last_update['gps_tags'][bernie_id] = datetime.now()
            
            if gad_data:
                gps_data[gad_id] = gad_data
                self.last_update['gps_tags'][gad_id] = datetime.now()
            
            self.data_cache['gps_tags'] = gps_data
            
            if gps_data:
                logger.info(f"GPS tags updated: {len(gps_data)} tags")
            
            return gps_data
            
        except Exception as e:
            logger.error(f"Failed to collect GPS tags data: {e}")
            return {}
    
    async def _get_gps_tag_location(self, tag_id: str, config: Dict[str, Any]) -> Optional[GPSLocationData]:
        """Get GPS location for a specific tag."""
        try:
            # Check if we have API configuration
            api_url = config.get('api_url')
            api_key = config.get('api_key')
            
            if api_url and api_key:
                # Use remote GPS tracking service
                return await self._get_remote_gps_location(tag_id, config)
            else:
                # Use simulated GPS data for testing
                return await self._get_simulated_gps_location(tag_id)
            
        except Exception as e:
            logger.error(f"Failed to get GPS location for tag {tag_id}: {e}")
            return None
    
    async def _get_remote_gps_location(self, tag_id: str, config: Dict[str, Any]) -> Optional[GPSLocationData]:
        """Get GPS location from remote API."""
        try:
            api_url = config.get('api_url')
            api_key = config.get('api_key')
            
            headers = {'Authorization': f'Bearer {api_key}'}
            params = {'tag_id': tag_id}
            
            response = await asyncio.get_event_loop().run_in_executor(
                None, lambda: requests.get(api_url, headers=headers, params=params, timeout=10)
            )
            
            if response.status_code == 200:
                data = response.json()
                return GPSLocationData(
                    timestamp=datetime.now(),
                    tag_id=tag_id,
                    latitude=data.get('latitude', 0.0),
                    longitude=data.get('longitude', 0.0),
                    altitude=data.get('altitude'),
                    speed=data.get('speed'),
                    heading=data.get('heading'),
                    source='remote_api'
                )
            
        except Exception as e:
            logger.error(f"Failed to get remote GPS location for tag {tag_id}: {e}")
        
        return None
    
    async def _get_simulated_gps_location(self, tag_id: str) -> GPSLocationData:
        """Get simulated GPS location for testing."""
        import random
        import math
        
        # Simulate GPS coordinates around a central point (e.g., Johannesburg)
        base_lat = -26.2041
        base_lon = 28.0473
        
        # Add some realistic variation (within ~10km)
        lat_variation = random.uniform(-0.1, 0.1)  # ~11km
        lon_variation = random.uniform(-0.1, 0.1)  # ~11km
        
        latitude = base_lat + lat_variation
        longitude = base_lon + lon_variation
        
        # Simulate movement
        speed = random.uniform(0, 60)  # km/h
        heading = random.uniform(0, 360)  # degrees
        
        return GPSLocationData(
            timestamp=datetime.now(),
            tag_id=tag_id,
            latitude=latitude,
            longitude=longitude,
            altitude=random.uniform(1400, 1800),  # Johannesburg elevation
            speed=speed,
            heading=heading,
            source='simulated'
        )
    
    async def _collect_telegram_mood(self) -> Optional[TelegramMoodData]:
        """Collect Telegram mood data."""
        try:
            config = self.config.get_section('data_sources').get('telegram_mood', {})
            bot_token = config.get('bot_token')
            chat_id = config.get('chat_id')
            
            if not bot_token or not chat_id:
                logger.warning("Missing Telegram configuration")
                return None
            
            # Get recent messages and extract emojis
            emojis = await self._get_telegram_emojis(bot_token, chat_id, config)
            
            if emojis:
                # Create mood string from last 6 emojis
                mood_string = ''.join(emojis[-6:])
                
                data = TelegramMoodData(
                    timestamp=datetime.now(),
                    mood_string=mood_string,
                    emojis=emojis[-6:],
                    message_count=len(emojis),
                    source='telegram_bot'
                )
                
                self.data_cache['telegram_mood'] = data
                self.last_update['telegram_mood'] = datetime.now()
                logger.info(f"Telegram mood updated: {mood_string}")
                
                return data
            
        except Exception as e:
            logger.error(f"Failed to collect Telegram mood data: {e}")
        
        return None
    
    async def _get_telegram_emojis(self, bot_token: str, chat_id: str, config: Dict[str, Any]) -> List[str]:
        """Get recent emojis from Telegram chat."""
        try:
            # This is a simplified implementation
            # In a real system, you'd use the python-telegram-bot library
            # to get actual message history and extract emojis
            
            # For now, simulate emoji collection
            import random
            
            # Common emojis for mood tracking
            mood_emojis = ['😊', '😢', '😡', '😴', '🤔', '🎉', '💪', '🔥', '💯', '👍', '👎', '❤️', '💔', '😎', '🤯']
            
            # Simulate collecting emojis from recent messages
            num_messages = random.randint(10, 50)
            collected_emojis = []
            
            for _ in range(num_messages):
                if random.random() < 0.3:  # 30% chance of emoji in message
                    collected_emojis.append(random.choice(mood_emojis))
            
            return collected_emojis
            
        except Exception as e:
            logger.error(f"Failed to get Telegram emojis: {e}")
            return []
    
    def get_power_reliability(self) -> Optional[PowerReliabilityData]:
        """Get current power reliability data."""
        return self.data_cache.get('power_reliability')
    
    def get_delivery_trust(self) -> Optional[DeliveryTrustData]:
        """Get current delivery trust data."""
        return self.data_cache.get('delivery_trust')
    
    def get_currency_rates(self) -> Optional[CurrencyData]:
        """Get current currency exchange rates."""
        return self.data_cache.get('currency_rates')
    
    def get_gps_tags(self) -> Dict[str, GPSLocationData]:
        """Get current GPS location data for all tags."""
        return self.data_cache.get('gps_tags', {})
    
    def get_telegram_mood(self) -> Optional[TelegramMoodData]:
        """Get current Telegram mood data."""
        return self.data_cache.get('telegram_mood')
    
    def get_all_data(self) -> Dict[str, Any]:
        """Get all current data."""
        return {
            'power_reliability': self.get_power_reliability(),
            'delivery_trust': self.get_delivery_trust(),
            'currency_rates': self.get_currency_rates(),
            'gps_tags': self.get_gps_tags(),
            'telegram_mood': self.get_telegram_mood(),
            'last_update': self.last_update
        }
    
    def should_update(self, data_type: str) -> bool:
        """Check if data type should be updated based on interval."""
        if data_type not in self.last_update or data_type not in self.update_intervals:
            return True
        
        last_update = self.last_update[data_type]
        interval = self.update_intervals[data_type]
        
        if not last_update:
            return True
        
        time_since_update = (datetime.now() - last_update).total_seconds()
        return time_since_update >= interval
    
    async def update_data(self, data_type: str):
        """Update specific data type."""
        if data_type == 'power_reliability':
            await self._collect_power_reliability()
        elif data_type == 'delivery_trust':
            await self._collect_delivery_trust()
        elif data_type == 'currency_rates':
            await self._collect_currency_rates()
        elif data_type == 'gps_tags':
            await self._collect_gps_tags()
        elif data_type == 'telegram_mood':
            await self._collect_telegram_mood()
        else:
            logger.warning(f"Unknown data type: {data_type}")
    
    def export_data_for_s3(self) -> Dict[str, Any]:
        """Export data in format suitable for S3 upload."""
        data = self.get_all_data()
        
        # Convert datetime objects to ISO strings for JSON serialization
        export_data = {}
        for key, value in data.items():
            if key == 'last_update':
                export_data[key] = {
                    k: v.isoformat() if v else None 
                    for k, v in value.items()
                }
            elif hasattr(value, '__dict__'):
                # Convert dataclass objects
                export_data[key] = asdict(value)
                # Convert datetime fields
                for field, field_value in export_data[key].items():
                    if isinstance(field_value, datetime):
                        export_data[key][field] = field_value.isoformat()
            else:
                export_data[key] = value
        
        return export_data 