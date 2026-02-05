# NTAG 424 DNA Visit Logging System for Home Care Workers

A secure, web-based clock-in system for home care workers using NTAG 424 DNA NFC tags. Workers tap an NFC tag at the client's location, enter their phone number, and automatically clock in with GPS verification.

## 🌟 Features

- **NTAG 424 DNA Security**: AES-128 CMAC verification prevents tag cloning and replay attacks
- **Cross-Platform**: Works on iOS and Android (no special apps needed)
- **Simple Workflow**: Tap NFC → Enter phone → Clock in
- **GPS Verification**: Mandatory GPS coordinates ensure physical presence
- **Phone Auto-Fill**: localStorage remembers phone number for faster future clock-ins
- **Admin Dashboard**: Streamlit-based management interface
- **Multi-Phone Support**: Workers can register multiple phone numbers

## 📋 System Requirements

- Python 3.10+
- MySQL 8.0
- NTAG 424 DNA NFC tags
- HTTPS server (required for NFC functionality)

## 🚀 Quick Start

### 1. Clone and Install Dependencies

```bash
cd project_newhomecare_nfclog
python -m pip install -r requirements.txt
```

### 2. Configure Environment

```bash
# Copy example environment file
copy .env.example .env

# Edit .env with your database credentials
notepad .env
```

Example `.env`:
```env
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_password
DB_NAME=homecare_nfc

SECRET_KEY=your-secret-key-change-this
DEBUG=True
SERVER_URL=http://localhost:8000
```

### 3. Create Database

```bash
# Connect to MySQL
mysql -u root -p

# Run schema
source database/schema.sql

# (Optional) Load sample data
source database/sample_data.sql
```

### 4. Run the Application

```bash
# Terminal 1: Start FastAPI backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Terminal 2: Start Streamlit admin
streamlit run admin.py --server.port 8501
```

Access:
- **API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs
- **Admin Dashboard**: http://localhost:8501

## 📱 NTAG 424 DNA Tag Programming

### Prerequisites

- NTAG 424 DNA tags (NXP)
- NFC-enabled Android phone
- **NFC TagWriter by NXP** app or **TagWriter by NXP** app

### Programming Steps

1. **Generate AES Key**

   ```python
   import secrets
   aes_key = secrets.token_hex(16)  # 32 hex characters
   print(f"AES Key: {aes_key}")
   ```

2. **Configure Tag in Admin Dashboard**
   - Go to Admin → NFC Tags
   - Click "Register New NTAG 424 DNA Tag"
   - Enter Tag UID (will be detected when you program)
   - Enter the generated AES key
   - Assign to client
   - Save

3. **Program the Tag (Using NFC TagWriter)**

   Open NFC TagWriter app and configure:

   - **Record Type**: URL with SUN Message
   - **URL Template**:
     ```
     https://yourdomain.com/clockin?picc_data={PICC}&cmac={CMAC}
     ```
   - **SUN Settings**:
     - Enable SUN Message
     - AES Key: (paste your 32-character hex key)
     - File Number: 02 (default)
     - Offset: 0
     - Length: Depends on UID length
   
   Tap the tag to program it.

4. **Test the Tag**
   - Tap the tag with your phone
   - Should open browser to: `https://yourdomain.com/clockin?picc_data=...&cmac=...`
   - If local testing, change URL to `http://your-local-ip:8000/clockin?...`

### URL Template Explanation

The NTAG 424 DNA generates a **SUN (Secure Unique NFC) message** with these parameters:

- `picc_data`: Contains UID + Read Counter (prevents replay attacks)
- `cmac`: AES-128 CMAC signature (proves authenticity)

The server verifies the CMAC using the AES key stored in the database.

## 🌐 Google Cloud Deployment

### 1. Setup Cloud SQL (MySQL)

```bash
gcloud sql instances create homecare-db \
    --database-version=MYSQL_8_0 \
    --tier=db-f1-micro \
    --region=australia-southeast1

gcloud sql databases create homecare_nfc --instance=homecare-db

gcloud sql users create dbuser --instance=homecare-db --password=your_password
```

Update `.env`:
```env
DB_HOST=/cloudsql/YOUR_PROJECT:REGION:INSTANCE
DB_USER=dbuser
DB_PASSWORD=your_password
```

### 2. Deploy to Compute Engine

```bash
# Create VM instance
gcloud compute instances create homecare-server \
    --zone=australia-southeast1-a \
    --machine-type=e2-small \
    --image-family=ubuntu-2204-lts \
    --image-project=ubuntu-os-cloud

# SSH into instance
gcloud compute ssh homecare-server --zone=australia-southeast1-a

# Install dependencies
sudo apt update
sudo apt install python3-pip python3-venv nginx certbot python3-certbot-nginx mysql-client

# Clone your code
git clone <your-repo>
cd project_newhomecare_nfclog

# Setup Python environment
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Setup database
mysql -h /cloudsql/YOUR_PROJECT:REGION:INSTANCE -u dbuser -p < database/schema.sql

# Configure environment
cp .env.example .env
nano .env
```

### 3. Setup HTTPS with Let's Encrypt

```bash
# Configure Nginx reverse proxy
sudo nano /etc/nginx/sites-available/homecare

# Add this configuration:
server {
    listen 80;
    server_name yourdomain.com;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}

# Enable site
sudo ln -s /etc/nginx/sites-available/homecare /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx

# Get SSL certificate
sudo certbot --nginx -d yourdomain.com
```

### 4. Run as System Service

Create `/etc/systemd/system/homecare.service`:

```ini
[Unit]
Description=Home Care NFC API
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/home/your-user/project_newhomecare_nfclog
Environment="PATH=/home/your-user/project_newhomecare_nfclog/venv/bin"
ExecStart=/home/your-user/project_newhomecare_nfclog/venv/bin/uvicorn main:app --host 127.0.0.1 --port 8000
Restart=always

[Install]
WantedBy=multi-user.target
```

Enable and start:
```bash
sudo systemctl daemon-reload
sudo systemctl enable homecare
sudo systemctl start homecare
```

## 🎯 Usage Workflow

### For Home Care Workers

1. **First Visit**:
   - Tap NFC tag at client's home
   - Browser opens to clock-in page
   - Enter phone number (Australian format)
   - Allow GPS location access
   - Click "Clock In"
   - Phone number is saved for next time

2. **Subsequent Visits**:
   - Tap NFC tag
   - Phone number auto-fills
   - Confirm and clock in

### For Administrators

1. **Access Dashboard**: http://yourdomain.com:8501
2. **Manage Workers**:
   - Add workers with multiple phone numbers
   - Set primary phone number
3. **Manage Clients**:
   - Add clients with address and GPS coordinates
4. **Register NFC Tags**:
   - Link tags to clients
   - Enter AES keys
5. **View Logs**:
   - Filter by worker, client, date
   - Download CSV reports
   - View analytics

## 🔒 Security Features

- **AES-128 CMAC**: Cryptographic verification of tags
- **Replay Attack Prevention**: Read counter in PICC data
- **GPS Verification**: Ensures physical presence
- **HTTPS Only**: Required for production use
- **Database Encryption**: Store AES keys securely

## 📊 Database Schema

```
workers (id, name, created_at, updated_at)
worker_phones (id, worker_id, phone_number, is_primary)
clients (id, client_id, name, address, latitude, longitude)
nfc_tags (id, tag_uid, client_id, aes_key, is_active)
visits (id, worker_id, phone_number, client_id, tag_uid, visited_at, lat, lng, cmac_verified)
```

## 🛠️ API Endpoints

- `GET /clockin?picc_data=...&cmac=...` - NFC redirect handler
- `POST /api/clockin/submit` - Submit clock-in with phone + GPS
- `GET /api/workers` - List all workers
- `GET /api/visits` - List recent visits

Full API documentation: http://localhost:8000/docs

## 🧪 Testing

### Simulate NFC Tag (without physical tag)

```python
from ntag424 import NTAG424Verifier

# Your AES key from database
aes_key = "DEADBEEFDEADBEEFDEADBEEFDEADBEEF"

# Simulate PICC data (UID + counter)
picc_data = "04E1F2A3B4C5D60001"

# Generate CMAC
verifier = NTAG424Verifier(aes_key)
# ... (implement CMAC generation for testing)
```

Then access:
```
http://localhost:8000/clockin?picc_data=04E1F2A3B4C5D60001&cmac=...
```

## 📝 License

MIT License - See LICENSE file

## 🆘 Support

For issues or questions:
- Check logs: `journalctl -u homecare -f`
- Database issues: Check MySQL connection and schema
- NFC tag issues: Verify AES key matches between tag and database

## 🙏 Acknowledgments

- NXP Semiconductors for NTAG 424 DNA technology
- FastAPI framework
- Streamlit for admin dashboard
