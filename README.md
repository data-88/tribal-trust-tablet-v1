# Tribal Trust Ledger - Oracle System

A real-time e-ink oracle system for monitoring power reliability, delivery trust, currency rates, and GPS tracking. Built for Raspberry Pi with e-ink display capabilities.

## 🚀 Key Features

### Core Monitoring
- **Power Reliability %** - Last 24 hours uptime monitoring
- **Delivery Trust Score** - Last 100 parcel deliveries success rate
- **Local Money Pulse** - USD-ZAR + BTC-ZAR micro-index tracking
- **GPS Direction Window** - Real-time tracking of "Bernie" and "Gad" GPS tags
- **Telegram Mood String** - Last 6 emojis from Telegram bot

### System Features
- **Always-On E-Ink Display** - Low-power, high-visibility information display
- **LED Indicators** - Visual feedback for data updates, errors, and heartbeat
- **Thermal Printer** - Weekly summary reports with key metrics
- **AWS S3 Integration** - Hourly data uploads for auditing and persistence
- **Heartbeat Monitoring** - 48-hour failure detection with emergency mode
- **Emergency Mode** - Automatic "LAST KNOWN GOOD" screen when compromised

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Tribal Trust Ledger                      │
├─────────────────────────────────────────────────────────────┤
│  Main Application (main.py)                                │
│  ├── Configuration Manager                                 │
│  ├── Data Manager                                          │
│  ├── Display Manager (E-Ink)                              │
│  ├── LED Manager                                           │
│  ├── Heartbeat Manager                                     │
│  ├── S3 Manager                                            │
│  ├── Thermal Printer Manager                               │
│  ├── Emergency Manager                                     │
│  └── Task Scheduler                                        │
└─────────────────────────────────────────────────────────────┘
```

## 📋 Requirements

### Hardware
- Raspberry Pi 4 (recommended) or similar single-board computer
- E-Ink display (4.2", 2.13", or 7.5" supported)
- LED indicators (3x - data update, error, heartbeat)
- Thermal printer (USB or serial)
- GPS module (for tag tracking)

### Software
- Python 3.8+
- Raspberry Pi OS (recommended)
- Required Python packages (see requirements.txt)

## 🛠️ Installation

### 1. Clone Repository
```bash
git clone <repository-url>
cd tribal-trust-tablet-v1
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure Environment
```bash
cp env.example .env
# Edit .env with your actual values
```

### 4. Configure System
```bash
# Edit config.yaml with your hardware and API settings
nano config.yaml
```

### 5. Setup System Service
```bash
# Create systemd service for auto-start
sudo cp tribal-trust-ledger.service /etc/systemd/system/
sudo systemctl enable tribal-trust-ledger
sudo systemctl start tribal-trust-ledger
```

## ⚙️ Configuration

### Environment Variables (.env)
```bash
# Telegram Bot
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_CHAT_ID=your_chat_id

# AWS S3
S3_BUCKET_NAME=your-bucket-name
AWS_REGION=us-east-1
AWS_ACCESS_KEY_ID=your_access_key
AWS_SECRET_ACCESS_KEY=your_secret_key

# Heartbeat Server
HEARTBEAT_SERVER_URL=https://your-server.com/heartbeat
```

### Configuration File (config.yaml)
```yaml
hardware:
  eink_display:
    type: "epd4in2"  # 4.2 inch e-ink display
    rotation: 0
    width: 400
    height: 300
  
  leds:
    data_update_pin: 18
    error_pin: 23
    heartbeat_pin: 24

data_sources:
  power_reliability:
    update_interval: 60  # 1 minute
  
  delivery_trust:
    update_interval: 300  # 5 minutes
  
  currency_rates:
    update_interval: 300  # 5 minutes
```

## 🚀 Usage

### Start the System
```bash
# Run directly
python main.py

# Or use system service
sudo systemctl start tribal-trust-ledger
sudo systemctl status tribal-trust-ledger
```

### Monitor Logs
```bash
# View real-time logs
tail -f /var/log/tribal_trust_ledger.log

# View system service logs
sudo journalctl -u tribal-trust-ledger -f
```

### Check System Status
```bash
# View system information
curl http://localhost:8080/status  # If web interface enabled
```

## 📊 Data Sources

### Power Reliability
- **Local Monitoring**: System uptime and power status
- **External APIs**: Integration with power monitoring services
- **Calculation**: 24-hour rolling window reliability percentage

### Delivery Trust
- **Delivery APIs**: Integration with parcel delivery services
- **Trust Score**: Success rate of last 100 deliveries
- **Historical Data**: Rolling window analysis

### Currency Rates
- **USD-ZAR**: Yahoo Finance integration
- **BTC-ZAR**: CCXT cryptocurrency exchange data
- **Update Frequency**: Every 5 minutes

### GPS Tracking
- **Bernie Tag**: GPS-enabled tracking device
- **Gad Tag**: GPS-enabled tracking device
- **Real-time Updates**: Location, heading, and speed data

### Telegram Mood
- **Bot Integration**: Automated emoji collection
- **Mood String**: Last 6 emojis from chat
- **Update Frequency**: Every minute

## 🔧 Development

### Project Structure
```
tribal-trust-tablet-v1/
├── main.py                 # Main application entry point
├── config.yaml            # Configuration file
├── requirements.txt       # Python dependencies
├── env.example           # Environment variables template
├── src/                  # Source code
│   ├── core/            # Core system components
│   │   ├── config_manager.py
│   │   ├── data_manager.py
│   │   ├── display_manager.py
│   │   ├── led_manager.py
│   │   ├── heartbeat_manager.py
│   │   ├── s3_manager.py
│   │   ├── thermal_printer.py
│   │   └── emergency_manager.py
│   └── utils/           # Utility functions
│       └── scheduler.py
└── tests/               # Test files
```

### Adding New Data Sources
1. Extend `DataManager` class
2. Add configuration in `config.yaml`
3. Update task scheduler
4. Add display formatting

### Customizing Display
1. Modify `DisplayManager` class
2. Update font sizes and layouts
3. Add new data sections
4. Test on actual e-ink hardware

## 🧪 Testing

### Run Tests
```bash
# Install test dependencies
pip install pytest pytest-asyncio

# Run tests
pytest tests/

# Run with coverage
pytest --cov=src tests/
```

### Hardware Testing
```bash
# Test LED functionality
python -c "from src.core.led_manager import LEDManager; import asyncio; asyncio.run(LEDManager(None).test_leds())"

# Test display
python -c "from src.core.display_manager import DisplayManager; import asyncio; asyncio.run(DisplayManager(None).test_display())"
```

## 📈 Monitoring & Maintenance

### System Health Checks
- **Heartbeat Monitoring**: Every 5 minutes
- **Resource Monitoring**: CPU, memory, disk usage
- **Emergency Conditions**: Automatic detection and response
- **Data Freshness**: 48-hour staleness threshold

### Data Persistence
- **S3 Uploads**: Every hour
- **Local Logs**: Rotated daily, kept for 5 days
- **Emergency Data**: Last known good state preservation
- **Weekly Reports**: Thermal printer summaries

### Troubleshooting
```bash
# Check system status
sudo systemctl status tribal-trust-ledger

# View recent logs
sudo journalctl -u tribal-trust-ledger --since "1 hour ago"

# Restart service
sudo systemctl restart tribal-trust-ledger

# Check hardware connections
ls /dev/ttyUSB*  # Thermal printer
ls /dev/gpio*    # GPIO devices
```

## 🔒 Security Features

- **Environment Variables**: Sensitive data stored in .env
- **API Key Management**: Secure credential handling
- **Emergency Mode**: Automatic failure detection
- **Data Validation**: Input sanitization and validation
- **Audit Trail**: Complete S3 data logging

## 🌐 API Integration

### Supported Services
- **Telegram Bot API**: Mood and emoji collection
- **AWS S3**: Data persistence and auditing
- **Yahoo Finance**: USD-ZAR exchange rates
- **CCXT**: Cryptocurrency exchange data
- **Custom APIs**: Power monitoring and delivery tracking

### Adding New APIs
1. Create new data source class
2. Add configuration parameters
3. Implement error handling
4. Add to data manager
5. Update display formatting

## 📱 Mobile & Remote Access

### Telegram Bot Commands
```
/status - System status
/health - Health metrics
/emergency - Emergency conditions
/restart - Restart system (admin only)
```

### Web Interface (Future)
- Real-time dashboard
- Configuration management
- System monitoring
- Data visualization

## 🤝 Contributing

1. Fork the repository
2. Create feature branch
3. Implement changes
4. Add tests
5. Submit pull request

### Development Guidelines
- Follow PEP 8 style guide
- Add type hints
- Include docstrings
- Write unit tests
- Update documentation

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- E-Ink display libraries
- Raspberry Pi community
- Open source contributors
- Hardware manufacturers

## 📞 Support

For support and questions:
- Create GitHub issue
- Check documentation
- Review logs
- Contact maintainers

---

**Tribal Trust Ledger** - Building trust through transparent, real-time data monitoring. 