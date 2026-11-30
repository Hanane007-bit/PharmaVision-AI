# PharmaVision-AI

An intelligent medical package recognition system that uses computer vision, OCR, and NLP to identify medications, extract information, and provide detailed medical guidance. The system can recognize medical packages through camera capture or text input, matching them against a database of known medications with fuzzy matching capabilities.

![Version](https://img.shields.io/badge/version-1.0.0-blue.svg)
![Python](https://img.shields.io/badge/python-3.10+-green.svg)
![React](https://img.shields.io/badge/react-19.2.0-blue.svg)
![FastAPI](https://img.shields.io/badge/fastapi-latest-teal.svg)

## 🌟 Features

### Core Capabilities

- **📸 Cloud Image Recognition**: Identify medication packages with a cloud vision model (no local AI model download)
- **🔍 OCR Text Extraction**: Extract text from medical package images using OCR.space API
- **🤖 NLP Pipeline**: Advanced natural language processing for entity extraction and analysis
- **🎯 Fuzzy Matching**: Intelligent matching of medical products even with typos or variations (e.g., "EFFERALGANMEE" → "Efferalgan")
- **💊 Medical Database**: Comprehensive database of medications with detailed information
- **📱 Auto-Capture**: Automatically capture images when medical products are recognized
- **🌐 Multi-language Support**: Handles French and Arabic text

### Information Extraction

- **Product Details**: Name, brand, active ingredient, dosage, form
- **Usage Instructions**: Dosage, frequency, maximum daily dose, duration, administration route
- **Warnings**: Severity-classified warnings (Critical 🔴, High 🟠, Medium 🟡, Low 🔵)
- **Storage Information**: Conservation conditions, temperature, expiration
- **Entity Highlighting**: Visual highlighting of extracted entities in text
- **Safety Summary**: Overall safety assessment

## 🚀 Quick Start

### Prerequisites

- Python 3.10 or higher
- Node.js 18+ and npm
- Docker Desktop (for PostgreSQL)
- OCR.space API key (free tier available)

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd mini-project-NLP
   ```

2. **Backend Setup**

   ```bash
   cd backend
   
   # Create virtual environment
   python3 -m venv venv
   source venv/bin/activate  # Linux/Mac
   # or: venv\Scripts\activate  # Windows
   
   # Install dependencies
   pip install -r requirements.txt
   
   # Download spaCy French model
   python -m spacy download fr_core_news_md
   ```

3. **Start PostgreSQL**

   From the project root:
   ```bash
   docker compose up -d db
   ```

   This creates a persistent PostgreSQL database named `medcover` on port `5432`.

4. **Environment Configuration**

   Create a `.env` file in the `backend/` directory:
   ```env
   # PostgreSQL is required for the medication catalogue
   DATABASE_URL=postgresql+psycopg://medcover:medcover@localhost:5432/medcover

   # Required for catalogue administration (POST, PUT, DELETE)
   ADMIN_API_KEY=choose-a-long-random-secret

   # Required for cloud image recognition and semantic text analysis
   GROQ_API_KEY=your_groq_api_key_here

   # Required for OCR mode and automatic camera detection
   OCR_SPACE_API_KEY=your_ocr_space_api_key_here
   ```

   Get your free API key from [OCR.space](https://ocr.space/ocrapi)

5. **Frontend Setup**

   ```bash
   # From project root
   npm install
   ```

### Running the Application

#### Option 1: Use the startup script (Recommended)

```bash
chmod +x start.sh
./start.sh
```

This will start both backend and frontend servers automatically.

#### Option 2: Manual startup

**Terminal 1 - Backend:**
```bash
cd backend
source venv/bin/activate  # Linux/Mac
uvicorn main:app --reload --port 8000
```

**Terminal 2 - Frontend:**
```bash
npm run dev
```

The application will be available at:
- **Frontend**: http://localhost:5173
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs

## 📖 Usage

### Camera Mode

1. Click on the camera icon to activate camera mode
2. Point your camera at a medical package
3. The system will automatically capture when it recognizes a medical product name
4. View detailed information including:
   - Product match with confidence score
   - Complete usage instructions
   - Warnings and contraindications
   - Storage requirements

### Text Input Mode

1. Paste or type medical package text
2. Click "Analyze" to process the text
3. View:
   - Highlighted entities in the text
   - Structured product information
   - Complete medical details from the database
   - Safety summary

### Supported Medical Products

The system recognizes various medications including:
- **Doliprane** (Paracetamol) - Various dosages (500mg, 1000mg)
- **Efferalgan** (Paracetamol)
- **Panadol** (Paracetamol)
- And more (managed through the `/api/medications` API)

### Fuzzy Matching Examples

The system can handle common OCR errors and variations:
- `EFFERALGANMEE` → `Efferalgan`
- `ÆDolipranet` → `Doliprane`
- `} Panadol: on > ÉtErEe Poracétanol"` → `Panadol`
- `500` or `1000` → Recognized as dosage when near drug names

## 🏗️ Project Structure

```
mini-project-NLP/
├── backend/
│   ├── main.py                 # FastAPI application entry point
│   ├── requirements.txt        # Python dependencies
│   ├── .env                    # Environment variables (create this)
│   ├── database.py             # PostgreSQL models and one-time seed import
│   ├── api/
│   │   ├── routes.py           # API endpoints
│   │   └── models.py           # Pydantic models for API
│   ├── nlp/
│   │   ├── preprocessing.py    # Text cleaning and normalization
│   │   ├── entity_extractor.py # Named entity recognition
│   │   ├── section_classifier.py # Section identification
│   │   ├── dosage_parser.py    # Dosage instruction parsing
│   │   ├── warning_detector.py # Warning extraction and classification
│   │   ├── medical_matcher.py  # Fuzzy matching for medical products
│   │   ├── image_matcher.py    # Image similarity matching
│   │   ├── ocr_processor.py    # OCR.space integration
│   │   ├── output_formatter.py # Structured output generation
│   │   └── llm_analyzer.py     # Optional LLM analysis
│   ├── data/
│   │   ├── medications.json    # Initial catalogue imported once into PostgreSQL
│   │   └── samples.py          # Test samples
│   └── tests/                  # Test scripts
├── src/
│   ├── App.jsx                 # Main React component
│   ├── App.css                 # Application styles
│   ├── components/
│   │   ├── CameraCapture.jsx   # Camera interface and auto-capture
│   │   ├── TextInput.jsx       # Text input component
│   │   ├── EntityHighlighter.jsx # Entity visualization
│   │   ├── ResultCards.jsx     # Medical information display
│   │   ├── InsightsPanel.jsx   # NLP insights
│   │   └── ProcessingDashboard.jsx # Processing status
│   └── main.jsx                # React entry point
├── public/                     # Reference images for matching
├── package.json               # Frontend dependencies
├── vite.config.js             # Vite configuration
├── start.sh                   # Startup script
├── docker-compose.yml          # PostgreSQL development service
└── README.md                  # This file
```

## 🔌 API Endpoints

### Text Analysis

**POST** `/api/analyze`
- Analyze medical packaging text
- Request body: `{ "text": "...", "use_llm": false }`
- Returns: Complete analysis with entities, instructions, warnings, storage info

### Image Recognition

**POST** `/api/recognize`
- Recognize medical product from image
- Request body: `{ "image": "base64_encoded_image" }`
- Returns: Recognized product with detailed information

**POST** `/api/match-image`
- Match image to reference images
- Request body: `{ "image": "base64_encoded_image" }`
- Returns: Similarity scores and best match

### OCR

**POST** `/api/ocr`
- Extract text from image
- Request body: `{ "image": "base64_encoded_image" }`
- Returns: Extracted text and confidence

### Utilities

**GET** `/api/samples`
- List available sample texts for testing

**GET** `/api/samples/{sample_id}`
- Get specific sample text

**GET** `/api/health`
- Health check endpoint

### Medication catalogue (PostgreSQL)

The legacy JSON catalogue is imported automatically only when the `medications`
table is empty. After that, all reads and updates use PostgreSQL dynamically.

- **GET** `/api/medications?search=doliprane` — list/search medications
- **GET** `/api/medications/{id}` — get one medication
- **POST** `/api/medications` — add a medication
- **PUT** `/api/medications/{id}` — update a medication
- **DELETE** `/api/medications/{id}` — delete a medication

Catalogue writes require the header `X-Admin-Key` with the value of
`ADMIN_API_KEY`; read endpoints remain public for the application.

### Importer un dataset JSON/CSV/XLSX

Téléchargez d’abord un référentiel autorisé, par exemple celui de la CNOPS ou
de l’AMMPS. Vérifiez sa licence et ses colonnes avant import. L’importeur ajoute
les médicaments sans supprimer les enregistrements existants.

```bash
cd backend
source venv/bin/activate

# Aperçu : aucune écriture dans PostgreSQL
python scripts/import_medications.py /chemin/referentiel.json --dry-run

# Import effectif
python scripts/import_medications.py /chemin/referentiel.json
```

Pour mettre à jour les médicaments ayant exactement le même nom, ajoutez
`--update-existing`. Les champs sensibles (posologie, avertissements et notices)
ne sont pas devinés par l’importeur : complétez-les et validez-les depuis une
source officielle.

Example creation request:

```json
{
  "name": "Example 500 mg",
  "brand": "Example",
  "active_ingredient": "Paracétamol",
  "dosage": "500 mg",
  "form": "Comprimés",
  "category": "Antalgique",
  "description": "Description du médicament.",
  "keywords": ["example", "paracetamol", "500"]
}
```

## 🧪 Testing

### Backend Tests

```bash
cd backend
source venv/bin/activate

# Test OCR and recognition
python test_api_ocr.py

# Test medical matching
python test_detailed_info.py

# Test image matching
python test_image_matcher.py
```

### Frontend Development

```bash
npm run dev      # Start dev server
npm run build    # Build for production
npm run lint     # Run linter
```

## 🛠️ Technologies

### Backend
- **FastAPI**: Modern Python web framework
- **spaCy**: NLP library for entity extraction
- **NLTK**: Natural language processing
- **Groq API**: Cloud vision recognition and semantic text analysis
- **OCR.space API**: OCR service
- **Pydantic**: Data validation
- **Uvicorn**: ASGI server
- **PostgreSQL + SQLAlchemy**: persistent medication catalogue

### Frontend
- **React 19**: UI framework
- **Vite**: Build tool and dev server
- **CSS3**: Styling with modern features

### Machine Learning
- **Cloud vision model**: Image understanding is performed by the configured API model

## 📝 Configuration

### Environment Variables

Create `backend/.env`:

```env
# Required database connection and catalogue write key
DATABASE_URL=postgresql+psycopg://medcover:medcover@localhost:5432/medcover
ADMIN_API_KEY=choose-a-long-random-secret

# Required external services
GROQ_API_KEY=your_groq_api_key_here
OCR_SPACE_API_KEY=your_api_key_here

# Optional: choose another vision-capable model available to your account
GROQ_VISION_MODEL=qwen/qwen3.8-27b
GROQ_TEXT_MODEL=openai/gpt-oss-20b

# Optional (for future LLM features)
# GROQ_TEXT_MODEL=openai/gpt-oss-20b
```

### Adding New Medications

Use `POST /api/medications` with the `X-Admin-Key` header. The JSON file is
only an initial seed and is no longer edited after PostgreSQL is running:

```json
{
  "name": "Product Name",
  "brand": "Brand Name",
  "active_ingredient": "Active Ingredient",
  "dosage": "500mg",
  "form": "comprimés",
  "category": "analgesic",
  "keywords": ["keyword1", "keyword2"],
  "detailed_info": {
    "instructions": { ... },
    "warnings": [ ... ],
    "storage": { ... }
  }
}
```

## 🐛 Troubleshooting

### OCR Not Working
- Verify `OCR_SPACE_API_KEY` is set in `backend/.env`
- Check API key validity at [OCR.space](https://ocr.space/ocrapi)
- Ensure image is clear and readable

### Image Matching Not Working
- Ensure reference images are in `public/` folder
- Check image format (JPEG, PNG supported)
- Verify image quality and lighting

### spaCy Model Missing
```bash
python -m spacy download fr_core_news_md
```

### Port Already in Use
- Backend: Change port in `uvicorn main:app --reload --port 8001`
- Frontend: Update `vite.config.js` or use `npm run dev -- --port 5174`

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License.

## 🙏 Acknowledgments

- **OCR.space** for OCR services
- **spaCy** for NLP capabilities
- **TensorFlow** for deep learning models
- Medical database compiled from public sources

## 📧 Support

For issues, questions, or contributions, please open an issue on the repository.

---

**Note**: This is a medical information system. Always consult healthcare professionals for medical advice. The system is for informational purposes only.
# PharmaVision-AI
