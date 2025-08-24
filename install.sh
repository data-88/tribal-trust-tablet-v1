#!/bin/bash

# Tribal Trust Ledger Installation Script
# This script installs and configures the Tribal Trust Ledger Oracle system

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
INSTALL_DIR="/opt/tribal-trust-ledger"
SERVICE_USER="tribal"
SERVICE_GROUP="tribal"
PYTHON_VERSION="3.8"

# Logging
LOG_FILE="/tmp/tribal-trust-ledger-install.log"

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Function to log messages
log_message() {
    echo "$(date '+%Y-%m-%d %H:%M:%S') - $1" | tee -a "$LOG_FILE"
}

# Function to check if running as root
check_root() {
    if [[ $EUID -ne 0 ]]; then
        print_error "This script must be run as root"
        exit 1
    fi
}

# Function to check Python version
check_python() {
    print_status "Checking Python version..."
    
    if command -v python3 &> /dev/null; then
        PYTHON_CMD="python3"
        PYTHON_VERSION_ACTUAL=$(python3 --version 2>&1 | awk '{print $2}' | cut -d. -f1,2)
        
        if [[ $(echo "$PYTHON_VERSION_ACTUAL >= $PYTHON_VERSION" | bc -l) -eq 1 ]]; then
            print_success "Python $PYTHON_VERSION_ACTUAL found"
        else
            print_error "Python $PYTHON_VERSION or higher required, found $PYTHON_VERSION_ACTUAL"
            exit 1
        fi
    else
        print_error "Python3 not found. Please install Python $PYTHON_VERSION or higher"
        exit 1
    fi
}

# Function to create service user
create_service_user() {
    print_status "Creating service user and group..."
    
    if ! getent group "$SERVICE_GROUP" > /dev/null 2>&1; then
        groupadd "$SERVICE_GROUP"
        print_success "Created group: $SERVICE_GROUP"
    else
        print_status "Group $SERVICE_GROUP already exists"
    fi
    
    if ! getent passwd "$SERVICE_USER" > /dev/null 2>&1; then
        useradd -r -g "$SERVICE_GROUP" -s /bin/false -d "$INSTALL_DIR" "$SERVICE_USER"
        print_success "Created user: $SERVICE_USER"
    else
        print_status "User $SERVICE_USER already exists"
    fi
}

# Function to install system dependencies
install_system_deps() {
    print_status "Installing system dependencies..."
    
    # Update package list
    apt-get update
    
    # Install required packages
    apt-get install -y \
        python3-pip \
        python3-venv \
        python3-dev \
        build-essential \
        git \
        curl \
        wget \
        supervisor \
        logrotate \
        nginx \
        ufw \
        fail2ban
    
    print_success "System dependencies installed"
}

# Function to create installation directory
create_install_dir() {
    print_status "Creating installation directory..."
    
    mkdir -p "$INSTALL_DIR"
    mkdir -p "$INSTALL_DIR/data"
    mkdir -p "$INSTALL_DIR/logs"
    mkdir -p "$INSTALL_DIR/config"
    
    # Set ownership
    chown -R "$SERVICE_USER:$SERVICE_GROUP" "$INSTALL_DIR"
    chmod -R 755 "$INSTALL_DIR"
    
    print_success "Installation directory created: $INSTALL_DIR"
}

# Function to copy application files
copy_application_files() {
    print_status "Copying application files..."
    
    # Copy source code
    cp -r src/ "$INSTALL_DIR/"
    cp main.py "$INSTALL_DIR/"
    cp requirements.txt "$INSTALL_DIR/"
    cp config.yaml "$INSTALL_DIR/"
    cp env.example "$INSTALL_DIR/"
    
    # Copy service file
    cp tribal-trust-ledger.service /etc/systemd/system/
    
    # Set ownership
    chown -R "$SERVICE_USER:$SERVICE_GROUP" "$INSTALL_DIR"
    
    print_success "Application files copied"
}

# Function to setup Python virtual environment
setup_python_env() {
    print_status "Setting up Python virtual environment..."
    
    cd "$INSTALL_DIR"
    
    # Create virtual environment
    sudo -u "$SERVICE_USER" python3 -m venv venv
    
    # Activate virtual environment and install dependencies
    source venv/bin/activate
    pip install --upgrade pip
    pip install -r requirements.txt
    
    print_success "Python virtual environment setup complete"
}

# Function to setup logging
setup_logging() {
    print_status "Setting up logging..."
    
    # Create log directory
    mkdir -p /var/log/tribal-trust-ledger
    
    # Set ownership
    chown -R "$SERVICE_USER:$SERVICE_GROUP" /var/log/tribal-trust-ledger
    
    # Create logrotate configuration
    cat > /etc/logrotate.d/tribal-trust-ledger << EOF
/var/log/tribal-trust-ledger/*.log {
    daily
    missingok
    rotate 5
    compress
    delaycompress
    notifempty
    create 644 $SERVICE_USER $SERVICE_GROUP
    postrotate
        systemctl reload tribal-trust-ledger > /dev/null 2>&1 || true
    endscript
}
EOF
    
    print_success "Logging setup complete"
}

# Function to setup firewall
setup_firewall() {
    print_status "Setting up firewall..."
    
    # Enable UFW
    ufw --force enable
    
    # Allow SSH
    ufw allow ssh
    
    # Allow HTTP/HTTPS if web interface is enabled
    ufw allow 80/tcp
    ufw allow 443/tcp
    
    # Allow custom ports if needed
    # ufw allow 8080/tcp
    
    print_success "Firewall configured"
}

# Function to setup fail2ban
setup_fail2ban() {
    print_status "Setting up fail2ban..."
    
    # Enable fail2ban
    systemctl enable fail2ban
    systemctl start fail2ban
    
    print_success "Fail2ban configured"
}

# Function to enable and start service
enable_service() {
    print_status "Enabling and starting service..."
    
    # Reload systemd
    systemctl daemon-reload
    
    # Enable service
    systemctl enable tribal-trust-ledger
    
    # Start service
    systemctl start tribal-trust-ledger
    
    # Check status
    if systemctl is-active --quiet tribal-trust-ledger; then
        print_success "Service started successfully"
    else
        print_error "Service failed to start"
        systemctl status tribal-trust-ledger
        exit 1
    fi
}

# Function to create configuration template
create_config_template() {
    print_status "Creating configuration template..."
    
    cat > "$INSTALL_DIR/config/README.md" << 'EOF'
# Tribal Trust Ledger Configuration

## Required Configuration Steps

1. **Environment Variables**
   ```bash
   cp env.example .env
   nano .env
   # Fill in your actual values for:
   # - TELEGRAM_BOT_TOKEN
   # - TELEGRAM_CHAT_ID
   # - S3_BUCKET_NAME
   # - AWS_REGION
   # - AWS_ACCESS_KEY_ID
   # - AWS_SECRET_ACCESS_KEY
   # - HEARTBEAT_SERVER_URL
   ```

2. **Hardware Configuration**
   ```bash
   nano config.yaml
   # Configure:
   # - E-ink display settings
   # - LED pin assignments
   # - GPS tag IDs
   # - Update intervals
   ```

3. **Test Configuration**
   ```bash
   # Test the system
   sudo systemctl restart tribal-trust-ledger
   sudo systemctl status tribal-trust-ledger
   tail -f /var/log/tribal-trust-ledger/tribal_trust_ledger.log
   ```

## Hardware Setup

- **E-Ink Display**: Connect to SPI/GPIO pins as configured
- **LEDs**: Connect to GPIO pins 18, 23, 24 (configurable)
- **Thermal Printer**: Connect via USB or serial port
- **GPS Module**: Connect to UART or USB

## Troubleshooting

- Check logs: `tail -f /var/log/tribal-trust-ledger/tribal_trust_ledger.log`
- Check service status: `sudo systemctl status tribal-trust-ledger`
- Check hardware connections: `ls /dev/ttyUSB*`, `ls /dev/gpio*`
EOF
    
    print_success "Configuration template created"
}

# Function to display installation summary
display_summary() {
    print_success "Installation completed successfully!"
    echo
    echo "Installation Summary:"
    echo "====================="
    echo "Installation Directory: $INSTALL_DIR"
    echo "Service User: $SERVICE_USER"
    echo "Service Group: $SERVICE_GROUP"
    echo "Log Directory: /var/log/tribal-trust-ledger"
    echo "Service Status: $(systemctl is-active tribal-trust-ledger)"
    echo
    echo "Next Steps:"
    echo "==========="
    echo "1. Configure environment variables:"
    echo "   nano $INSTALL_DIR/.env"
    echo
    echo "2. Configure hardware settings:"
    echo "   nano $INSTALL_DIR/config.yaml"
    echo
    echo "3. Test the system:"
    echo "   sudo systemctl restart tribal-trust-ledger"
    echo "   sudo systemctl status tribal-trust-ledger"
    echo
    echo "4. View logs:"
    echo "   tail -f /var/log/tribal-trust-ledger/tribal_trust_ledger.log"
    echo
    echo "5. Check hardware connections and test display"
    echo
    echo "Documentation: $INSTALL_DIR/config/README.md"
    echo "Installation Log: $LOG_FILE"
}

# Main installation function
main() {
    log_message "Starting Tribal Trust Ledger installation"
    
    print_status "Starting Tribal Trust Ledger Oracle installation..."
    echo
    
    # Check prerequisites
    check_root
    check_python
    
    # Installation steps
    create_service_user
    install_system_deps
    create_install_dir
    copy_application_files
    setup_python_env
    setup_logging
    setup_firewall
    setup_fail2ban
    enable_service
    create_config_template
    
    # Display summary
    display_summary
    
    log_message "Installation completed successfully"
}

# Run main function
main "$@" 