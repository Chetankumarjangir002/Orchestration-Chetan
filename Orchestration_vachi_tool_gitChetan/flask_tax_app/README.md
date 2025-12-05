# 🚀 Tax Processing Orchestration - Flask Web Interface

A professional web interface for the AI-powered tax document processing system. Built with Flask, featuring real-time processing updates and intelligent workflow orchestration.

## ✨ Features

- **Natural Language Interface**: Describe what you want in plain English
- **AI-Powered Orchestration**: Intelligent workflow selection and parameter extraction
- **Real-Time Updates**: Server-Sent Events (SSE) for live progress tracking
- **Multiple Workflows**:
  - Tax Package Generation (cover letters + forms)
  - Engagement Letters Generation
  - Complete Workflow (both)
- **Drag & Drop File Upload**: Easy Excel file uploads
- **Professional UI**: Clean design with purple branding (#413178)
- **Download Generated Files**: Direct download links for all outputs

---

## 📋 Prerequisites

- Python 3.11+
- Your existing `vachi_crewai` project with:
  - `intelligent_orchestrator.py`
  - `tax_orchestration_main.py`
  - `tools/tax_tools.py`
  - All utility modules and templates
- GEMINI_API_KEY environment variable

---

## 🏗️ Project Structure

```
flask_tax_app/
├── app.py                      # Main Flask application
├── requirements.txt            # Python dependencies
├── .env                        # Environment variables (create this)
├── templates/                  # HTML templates
│   ├── index.html             # Landing page
│   ├── processing.html        # Processing with live updates
│   ├── result.html            # Results with downloads
│   └── error.html             # Error page
├── static/                     # Static assets
│   ├── css/
│   │   └── style.css          # Custom styles
│   └── js/
│       ├── upload.js          # File upload handler
│       └── main.js            # Main JavaScript
└── uploads/                    # Temporary file uploads (auto-created)
```

---

## 🔧 Installation

### Step 1: Place Flask App in Your Project

```bash
# Navigate to your vachi_crewai project
cd /path/to/vachi_crewai

# Copy the flask_tax_app folder into your project
# The structure should be:
# vachi_crewai/
# ├── intelligent_orchestrator.py
# ├── tax_orchestration_main.py
# ├── tools/
# ├── agents/
# ├── utils/
# ├── templates/
# └── flask_tax_app/  ← New folder
```

### Step 2: Install Dependencies

```bash
# Navigate to flask_tax_app
cd flask_tax_app

# Install requirements
pip install -r requirements.txt
```

### Step 3: Configure Environment

Create a `.env` file in the `flask_tax_app` directory:

```bash
# Create .env file
touch .env
```

Add your Gemini API key:

```env
GEMINI_API_KEY=your_gemini_api_key_here
```

### Step 4: Verify File Paths

Make sure the following paths in `app.py` are correct:

```python
# Line 18-19: Path to parent directory with intelligent_orchestrator
PARENT_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(PARENT_DIR))

# Line 158: Output directory for downloads
output_base = Path(r"D:\Vanshita sharma\Output")
```

---

## 🚀 Running the Application

### Development Mode

```bash
# From flask_tax_app directory
python app.py
```

The application will start on `http://localhost:5000`

### Production Mode (using Gunicorn)

```bash
gunicorn -w 4 -b 0.0.0.0:5000 --timeout 300 app:app
```

---

## 📖 Usage

### 1. **Access the Application**
Open your browser and navigate to `http://localhost:5000`

### 2. **Enter Your Request**
In the prompt field, describe what you want:
- "Generate tax package for ABC Nonprofit, preliminary draft"
- "Create engagement letters for clients in my Excel"
- "Do everything for XYZ Corp - tax and engagement letter"

### 3. **Upload Files**
- **Tax Package**: Upload cover letter Excel
- **Engagement Letters**: Upload client data Excel
- **Complete**: Upload both files

### 4. **Add Parameters (Optional)**
Fill in additional details:
- Client Name
- Tax Year
- Draft Type (Preliminary/Revised/Final)
- Client Type (Exempt Organization/Individual/Business)
- Firm (Harshwal/Bluearrow)

### 5. **Submit**
Click "Generate Documents" and watch real-time progress

### 6. **Download Results**
Download generated files from the results page

---

## 🎨 Customization

### Branding

Update colors in `static/css/style.css`:

```css
:root {
    --purple-primary: #413178;  /* Your primary color */
    --purple-dark: #332658;     /* Darker shade */
    --purple-light: #5a4499;    /* Lighter shade */
}
```

### Workflow Types

Modify workflow logic in `app.py` or extend the orchestrator.

---

## 🔒 Security Considerations

### For Production:

1. **Environment Variables**: Never commit `.env` file
2. **File Upload Limits**: Set appropriate `MAX_CONTENT_LENGTH`
3. **File Validation**: Only allow Excel files
4. **Download Security**: Validate file paths to prevent directory traversal
5. **Session Security**: Use strong `SECRET_KEY`
6. **HTTPS**: Always use HTTPS in production
7. **File Cleanup**: Implement periodic cleanup of uploads folder

### Recommended Production Settings:

```python
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY')
app.config['SESSION_COOKIE_SECURE'] = True  # HTTPS only
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
```

---

## 🐛 Troubleshooting

### Issue: "GEMINI_API_KEY not found"
**Solution**: Create `.env` file with your API key

### Issue: "No module named 'intelligent_orchestrator'"
**Solution**: Verify `PARENT_DIR` path in `app.py` points to your vachi_crewai directory

### Issue: "File not found" when downloading
**Solution**: Check output directory path in `app.py` (line 158)

### Issue: SSE connection fails
**Solution**: 
- Check browser console for errors
- Verify Flask is running with `threaded=True`
- Try a different browser

### Issue: Upload fails
**Solution**:
- Verify file size is under 50MB
- Check file format (.xlsx, .xls, .csv)
- Ensure uploads folder exists and is writable

---

## 📊 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Landing page |
| `/upload` | POST | File upload |
| `/process` | POST | Start workflow processing |
| `/stream/<task_id>` | GET | SSE stream for progress |
| `/processing` | GET | Processing page |
| `/result` | GET | Results page |
| `/download/<filepath>` | GET | Download generated file |
| `/clear-session` | POST | Clear session data |
| `/health` | GET | Health check |

---

## 🔄 Workflow Types

### 1. Tax Package
**Required**:
- `client_name`
- `excel_path` (cover letter data)

**Optional**:
- `draft_type`
- `tax_year`
- `completion_date`
- `form_paths`

### 2. Engagement Letters
**Required**:
- `excel_path` (client data)
- `client_type`
- `firm_type`

**Optional**:
- `output_format`

### 3. Complete
**Required**:
- `client_name`
- `tax_excel_path`
- `engagement_excel_path`
- `client_type`
- `firm_type`

**Optional**:
- All optional fields from both workflows

---

## 🎯 Future Enhancements

- [ ] User authentication and authorization
- [ ] Job queue for handling multiple concurrent requests
- [ ] Email notifications on completion
- [ ] Advanced reporting and analytics
- [ ] Batch processing interface
- [ ] Template customization UI
- [ ] Audit trail and logging dashboard

---

## 📝 License

This project is part of Harshwal & Company LLP and Vachi.ai.

---

## 🤝 Support

For issues or questions:
1. Check the troubleshooting section
2. Review logs in console/terminal
3. Contact your system administrator

---

## 🙏 Credits

Built with:
- **Flask** - Web framework
- **Bootstrap 5** - UI framework
- **CrewAI** - Agent orchestration
- **Google Gemini** - AI model
- **Server-Sent Events** - Real-time updates

Developed by **Harshwal & Company LLP** and **Vachi.ai**
