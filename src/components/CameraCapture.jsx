import { useState, useRef, useCallback, useEffect } from 'react'

const getQualityMessage = (wordCount, confidence) => {
    if (wordCount >= 15 && confidence >= 0.4) return '✅ Prêt à capturer !'
    if (wordCount < 8) return 'Rapprochez-vous du texte'
    if (confidence < 0.3) return 'Améliorez l’éclairage ou la mise au point'
    return 'Qualité en amélioration…'
}

function CameraCapture({ onImageCapture, onVisionRecognize, isLoading, apiBase = '/api' }) {
    const [isStreaming, setIsStreaming] = useState(false)
    const [capturedImage, setCapturedImage] = useState(null)
    const [optimizedImage, setOptimizedImage] = useState(null) // Compressed version for API
    const [error, setError] = useState(null)
    const [autoScan, setAutoScan] = useState(false)
    const [visionMode, setVisionMode] = useState(true) // Default to vision mode for better recognition
    const [scanStatus, setScanStatus] = useState(null) // { detected: number, quality: string }
    const [scanProgress, setScanProgress] = useState(0)

    const videoRef = useRef(null)
    const canvasRef = useRef(null)
    const streamRef = useRef(null)
    const scanIntervalRef = useRef(null)
    const scanCountRef = useRef(0)
    const scanInFlightRef = useRef(false)
    const containsMedicalNameRef = useRef(null)

    // Minimum requirements for auto-capture
    const MIN_WORDS_REQUIRED = 15
    const MIN_CONFIDENCE = 0.4
    const SCAN_INTERVAL_MS = 1500

    const startCamera = useCallback(async () => {
        try {
            setError(null)
            const stream = await navigator.mediaDevices.getUserMedia({
                video: {
                    facingMode: 'environment',
                    width: { ideal: 1280 },
                    height: { ideal: 720 }
                }
            })

            if (videoRef.current) {
                videoRef.current.srcObject = stream
                streamRef.current = stream
                setIsStreaming(true)
            }
        } catch (err) {
            setError('Impossible d’accéder à la caméra. Autorisez son utilisation dans le navigateur.')
            console.error('Camera error:', err)
        }
    }, [])

    const stopCamera = useCallback(() => {
        // Stop auto-scan
        if (scanIntervalRef.current) {
            clearInterval(scanIntervalRef.current)
            scanIntervalRef.current = null
        }
        setAutoScan(false)
        setScanStatus(null)
        setScanProgress(0)
        scanCountRef.current = 0

        if (streamRef.current) {
            streamRef.current.getTracks().forEach(track => track.stop())
            streamRef.current = null
        }
        if (videoRef.current) {
            videoRef.current.srcObject = null
        }
        setIsStreaming(false)
    }, [])

    // Optimized image capture - resize and compress for faster processing
    const MAX_IMAGE_SIZE = 800 // Max width/height for faster API processing
    const IMAGE_QUALITY = 0.7 // Compression quality (0.7 = good balance)

    const captureFrame = useCallback((forPreview = false) => {
        if (!videoRef.current || !canvasRef.current) return null

        const video = videoRef.current
        const canvas = canvasRef.current
        const ctx = canvas.getContext('2d')

        // Calculate optimal size (preserve aspect ratio)
        let width = video.videoWidth
        let height = video.videoHeight

        // Only resize if larger than max size (for API calls, not preview)
        if (!forPreview && (width > MAX_IMAGE_SIZE || height > MAX_IMAGE_SIZE)) {
            if (width > height) {
                height = Math.round((height / width) * MAX_IMAGE_SIZE)
                width = MAX_IMAGE_SIZE
            } else {
                width = Math.round((width / height) * MAX_IMAGE_SIZE)
                height = MAX_IMAGE_SIZE
            }
        }

        canvas.width = width
        canvas.height = height
        ctx.drawImage(video, 0, 0, width, height)

        // Return compressed JPEG
        return canvas.toDataURL('image/jpeg', forPreview ? 0.85 : IMAGE_QUALITY)
    }, [])

    const captureImage = useCallback(() => {
        // Capture high quality for preview display
        const previewImage = captureFrame(true)
        // Capture optimized for API (smaller, compressed)
        const apiImage = captureFrame(false)
        if (previewImage) {
            setCapturedImage(previewImage)
            setOptimizedImage(apiImage) // Store optimized version for API calls
            stopCamera()
        }
    }, [captureFrame, stopCamera])

    // Medical names to detect (from medications.json)
    // Include variations for better detection (e.g., "dolipran" without 'e')
    // Common dosage numbers are included to help with detection
    const MEDICAL_NAMES = [
        'doliprane', 'dolipran', 'paracetamol', 'efferalgan', 'panadol', 'advil', 'ibuprofene',
        'spasfon', 'phloroglucinol', 'extra', 'advance', 'comprimés', 'sachets',
        '1000', '500', '400', '80', 'mg', '200', '250', '600', '750', '2000'
    ]
    
    // Common dosage values (in mg) - these numbers are likely dosages when found near drug names
    const COMMON_DOSAGES = [80, 200, 250, 400, 500, 600, 750, 1000, 2000]

    // Calculate Levenshtein distance between two strings (optimized to prevent stack issues)
    const levenshteinDistance = (str1, str2) => {
        const m = str1.length
        const n = str2.length
        
        // Safety check: if strings are too different in length, return max distance
        if (Math.abs(m - n) > 50) return Math.max(m, n)
        
        // Safety check: limit computation for very long strings
        if (m > 100 || n > 100) {
            // For very long strings, use a simplified comparison
            const shorter = m < n ? str1 : str2
            const longer = m < n ? str2 : str1
            if (longer.includes(shorter)) {
                return longer.length - shorter.length
            }
            return Math.max(m, n) // Return max distance as fallback
        }
        
        const dp = Array(m + 1).fill(null).map(() => Array(n + 1).fill(0))

        for (let i = 0; i <= m; i++) dp[i][0] = i
        for (let j = 0; j <= n; j++) dp[0][j] = j

        for (let i = 1; i <= m; i++) {
            for (let j = 1; j <= n; j++) {
                if (str1[i - 1] === str2[j - 1]) {
                    dp[i][j] = dp[i - 1][j - 1]
                } else {
                    dp[i][j] = Math.min(
                        dp[i - 1][j] + 1,      // deletion
                        dp[i][j - 1] + 1,      // insertion
                        dp[i - 1][j - 1] + 1   // substitution
                    )
                }
            }
        }

        return dp[m][n]
    }

    // Calculate similarity ratio (0-1) between two strings
    const similarityRatio = (str1, str2) => {
        const maxLen = Math.max(str1.length, str2.length)
        if (maxLen === 0) return 1.0
        const distance = levenshteinDistance(str1.toLowerCase(), str2.toLowerCase())
        return 1 - (distance / maxLen)
    }

    // Normalize string: remove special characters, accents, and normalize case
    const normalizeString = (str) => {
        return str
            .toLowerCase()
            .normalize('NFD') // Decompose accented characters
            .replace(/[\u0300-\u036f]/g, '') // Remove diacritics
            .replace(/[^a-z0-9]/g, '') // Remove non-alphanumeric
    }

    // Check if text contains medical package indicators with fuzzy matching
    const containsMedicalName = (text) => {
        if (!text) return false
        
        // Clean up text first (remove extra whitespace, newlines)
        const textCleaned = text.replace(/\s+/g, ' ').trim()
        const textLower = textCleaned.toLowerCase()
        const normalizedText = normalizeString(textLower)
        
        // Check for common dosage numbers near drug names (e.g., "Doliprane 500", "500mg Doliprane")
        const numbers = textCleaned.match(/\b(\d{3,4})\b/g) || []
        const hasDosageNumber = numbers.some(num => COMMON_DOSAGES.includes(parseInt(num)))
        
        // If we find a dosage number, check if there's a drug name nearby
        if (hasDosageNumber) {
            // Check if any medical name (drug name, not just numbers) is in the text
            const drugNames = MEDICAL_NAMES.filter(name => name.length >= 4 && !/^\d+$/.test(name))
            for (const drugName of drugNames) {
                if (textLower.includes(drugName.toLowerCase())) {
                    return true  // Found drug name + dosage number
                }
            }
        }
        
        // First, check full text BEFORE normalization (handles cases like "Panadol:" with special chars)
        // This is the fastest and most reliable check
        for (const medicalName of MEDICAL_NAMES) {
            const medicalLower = medicalName.toLowerCase()
            // Check in original lowercase text (handles "Panadol:" case)
            if (textLower.includes(medicalLower)) {
                return true
            }
        }
        
        // Then check normalized text for exact matches
        for (const medicalName of MEDICAL_NAMES) {
            const normalizedMedical = normalizeString(medicalName)
            
            // Direct substring check in normalized text (case-insensitive)
            if (normalizedText.includes(normalizedMedical) || normalizedMedical.includes(normalizedText.substring(0, Math.min(normalizedText.length, normalizedMedical.length + 2)))) {
                return true
            }
        }
        
        // Also check individual words (for better fuzzy matching)
        // Split on more characters including special ones, but also extract words that might have special chars attached
        // First, try splitting on common delimiters
        let words = textLower
            .split(/[\s\-_.,;:!?()[\]{}|\\/<>"']+/)
            .filter(word => word.length >= 3) // Only check words with 3+ characters
        
        // Also extract potential words by removing special characters from the beginning/end
        // This handles cases like ":Panadol" or "Panadol:"
        const cleanedWords = textLower
            .replace(/[^a-z0-9\s]/g, ' ') // Replace special chars with spaces
            .split(/\s+/)
            .filter(word => word.length >= 3)
        
        // Combine and deduplicate
        words = [...new Set([...words, ...cleanedWords])]
        
        // Check each word against medical names (limit to prevent excessive computation)
        const maxWordsToCheck = 50 // Limit number of words to check
        const wordsToCheck = words.slice(0, maxWordsToCheck)
        
        for (const word of wordsToCheck) {
            const normalizedWord = normalizeString(word)
            
            // Skip if word is too long (likely not a medical name)
            if (normalizedWord.length > 30) continue
            
            for (const medicalName of MEDICAL_NAMES) {
                const normalizedMedical = normalizeString(medicalName)
                
                // Exact match (after normalization)
                if (normalizedWord.includes(normalizedMedical) || normalizedMedical.includes(normalizedWord)) {
                    return true
                }
                
                // Skip fuzzy matching for very different lengths (performance optimization)
                const lengthDiff = Math.abs(normalizedWord.length - normalizedMedical.length)
                if (lengthDiff > 10) continue
                
                // Fuzzy match: check if similarity is high enough
                // For short words (3-5 chars), require higher similarity
                // For longer words, allow more variation
                const minLength = Math.min(normalizedWord.length, normalizedMedical.length)
                const maxLength = Math.max(normalizedWord.length, normalizedMedical.length)
                
                // Skip if words are too different in length
                if (maxLength > 0 && minLength / maxLength < 0.5) continue
                
                // Calculate similarity
                const similarity = similarityRatio(normalizedWord, normalizedMedical)
                
                // Dynamic threshold based on word length
                let threshold = 0.6 // Default 60% similarity
                if (minLength <= 4) {
                    threshold = 0.7 // 70% for short words (like "mg", "500")
                } else if (minLength >= 8) {
                    threshold = 0.55 // 55% for long words (more tolerant)
                }
                
                // Also check if one word contains most of the other (for typos like "EFFERALGANMEE")
                const containsMost = 
                    (normalizedWord.length >= normalizedMedical.length * 0.7 && 
                     normalizedWord.includes(normalizedMedical.substring(0, Math.max(3, normalizedMedical.length - 2)))) ||
                    (normalizedMedical.length >= normalizedWord.length * 0.7 && 
                     normalizedMedical.includes(normalizedWord.substring(0, Math.max(3, normalizedWord.length - 2))))
                
                if (similarity >= threshold || containsMost) {
                    return true
                }
            }
        }
        
        // Also check for medical names in the full text with sliding window (for cases like "PanadolExtra" or "Panadol 500")
        // Only do this if text is long enough and we haven't found a match yet
        if (normalizedText.length >= 4) {
            for (const medicalName of MEDICAL_NAMES) {
                const normalizedMedical = normalizeString(medicalName)
                if (normalizedMedical.length < 4) continue // Skip very short names
                
                // Safety check: ensure we don't have negative loop bounds
                const maxStart = normalizedText.length - normalizedMedical.length + 2
                if (maxStart < 0) continue
                
                // Limit sliding window to prevent excessive computation
                const windowSize = Math.min(maxStart, 100) // Max 100 iterations per medical name
                
                // Check if medical name appears in text (with some tolerance for extra characters)
                for (let i = 0; i <= windowSize; i++) {
                    const endIndex = Math.min(i + normalizedMedical.length + 2, normalizedText.length)
                    const substring = normalizedText.substring(i, endIndex)
                    
                    // Skip if substring is too short
                    if (substring.length < normalizedMedical.length - 1) continue
                    
                    const similarity = similarityRatio(normalizedMedical, substring)
                    if (similarity >= 0.75) { // 75% similarity for substring matches
                        return true
                    }
                }
            }
        }
        
        return false
    }
    containsMedicalNameRef.current = containsMedicalName

    // Cloud OCR detects package text during the preview. Cloud vision runs only
    // after capture, avoiding a paid vision request every 1.5 seconds.
    const quickScan = useCallback(async () => {
        if (!isStreaming || isLoading || scanInFlightRef.current) return

        const imageData = captureFrame()
        if (!imageData) return

        scanInFlightRef.current = true

        try {
            setScanProgress(prev => (prev + 1) % 4)

            let medicalDetected = false
            let detectedName = null
            let matchConfidence = 0

            // Use cloud OCR for live detection.
            if (!medicalDetected) {
                const response = await fetch(`${apiBase}/ocr`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ image: imageData, use_llm: false }),
                })

                if (response.ok) {
                    const data = await response.json()
                    const ocrResult = data.ocr_result

                    if (ocrResult) {
                        const wordCount = ocrResult.word_count || 0
                        const confidence = ocrResult.confidence || 0
                        const extractedText = ocrResult.text || ''

                        // Check if medical name is detected in OCR text
                        if (containsMedicalNameRef.current?.(extractedText)) {
                            medicalDetected = true
                            detectedName = 'Emballage de médicament détecté'
                            matchConfidence = confidence
                        }

                        let quality = 'poor'
                        if (medicalDetected || (wordCount >= MIN_WORDS_REQUIRED && confidence >= MIN_CONFIDENCE)) {
                            quality = 'good'
                        } else if (wordCount >= 8 || confidence >= 0.3) {
                            quality = 'fair'
                        }

                        setScanStatus({
                            detected: wordCount,
                            confidence: Math.round(confidence * 100),
                            quality,
                            message: medicalDetected 
                                ? `✅ ${detectedName} !`
                                : getQualityMessage(wordCount, confidence),
                            medicalDetected,
                            detectedName
                        })
                    }
                } else {
                    if (response.status === 503) {
                        setAutoScan(false)
                        setError('OCR indisponible : configurez OCR_SPACE_API_KEY avant d’activer le scan automatique.')
                    }
                    setScanStatus({ 
                        detected: 0, 
                        quality: 'poor', 
                        message: medicalDetected ? `✅ ${detectedName} !` : 'Analyse en cours…',
                        medicalDetected,
                        detectedName
                    })
                }
            } else {
                // Image matching succeeded
                setScanStatus({
                    detected: 0,
                    confidence: Math.round(matchConfidence * 100),
                    quality: 'good',
                    message: `✅ ${detectedName} !`,
                    medicalDetected: true,
                    detectedName
                })
            }

            // Auto-capture if medical package is detected
            if (medicalDetected && autoScan) {
                scanCountRef.current++

                // Require 2 consecutive detections to avoid false positives
                if (scanCountRef.current >= 2) {
                    const previewImage = captureFrame(true)
                    setCapturedImage(previewImage)
                    setOptimizedImage(imageData)
                    stopCamera()

                    // Auto-trigger analysis based on mode
                    if (visionMode && onVisionRecognize) {
                        onVisionRecognize(imageData)
                    } else if (onImageCapture) {
                        onImageCapture(imageData)
                    }
                }
            } else if (medicalDetected) {
                // Reset counter if detection stops
                scanCountRef.current = 0
            } else {
                // Reset counter if no detection
                scanCountRef.current = 0
            }
        } catch (err) {
            console.error('Scan error:', err)
            setScanStatus({ 
                detected: 0, 
                quality: 'error', 
                message: 'Analyse en cours…',
                medicalDetected: false
            })
        } finally {
            scanInFlightRef.current = false
        }
    }, [isStreaming, isLoading, captureFrame, apiBase, autoScan, stopCamera, onImageCapture, onVisionRecognize, visionMode])

    // Start/stop auto-scanning
    useEffect(() => {
        if (autoScan && isStreaming && !isLoading) {
            // Initial scan
            quickScan()

            // Set up interval
            scanIntervalRef.current = setInterval(quickScan, SCAN_INTERVAL_MS)
        } else if (scanIntervalRef.current) {
            clearInterval(scanIntervalRef.current)
            scanIntervalRef.current = null
        }

        return () => {
            if (scanIntervalRef.current) {
                clearInterval(scanIntervalRef.current)
            }
        }
    }, [autoScan, isStreaming, isLoading, quickScan])

    const toggleAutoScan = () => {
        setAutoScan(prev => !prev)
        if (!autoScan) {
            setScanStatus(null)
            scanCountRef.current = 0
        }
    }

    const retakePhoto = () => {
        setCapturedImage(null)
        setOptimizedImage(null)
        setScanStatus(null)
        startCamera()
    }

    const analyzeImage = () => {
        // Use optimized (smaller) image for faster API processing
        const imageToSend = optimizedImage || capturedImage
        if (imageToSend) {
            if (visionMode && onVisionRecognize) {
                onVisionRecognize(imageToSend)
            } else if (onImageCapture) {
                onImageCapture(imageToSend)
            }
        }
    }

    const toggleVisionMode = () => {
        setVisionMode(prev => !prev)
    }

    const getScanIndicator = () => {
        const dots = ['⠋', '⠙', '⠹', '⠸', '⠼', '⠴', '⠦', '⠧', '⠇', '⠏']
        return dots[scanProgress % dots.length]
    }

    return (
        <div className="camera-capture">
            <div className="camera-header">
                <h3>📷 Analyse par caméra</h3>
                <p>Pointez la caméra vers l’emballage du médicament</p>
                <div className="mode-toggle">
                    <button
                        className={`mode-btn ${visionMode ? 'active' : ''}`}
                        onClick={toggleVisionMode}
                        title="L’IA analyse l’image capturée"
                    >
                        {visionMode ? '🧠 Vision IA' : '📝 Mode OCR'}
                    </button>
                    <span className="mode-info">
                        {visionMode
                            ? '☁️ L’IA analyse l’image capturée'
                            : '📄 Extrait le texte puis l’analyse'}
                    </span>
                </div>
            </div>

            {error && (
                <div className="camera-error">
                    <span>⚠️</span> {error}
                </div>
            )}

            <div className="camera-preview">
                {!isStreaming && !capturedImage && (
                    <div className="camera-placeholder">
                        <span className="camera-icon">📷</span>
                        <p>Cliquez sur « Démarrer la caméra »</p>
                    </div>
                )}

                <video
                    ref={videoRef}
                    autoPlay
                    playsInline
                    muted
                    style={{ display: isStreaming ? 'block' : 'none' }}
                />

                {capturedImage && (
                    <img src={capturedImage} alt="Image capturée" className="captured-image" />
                )}

                <canvas ref={canvasRef} style={{ display: 'none' }} />

                {/* Auto-scan overlay */}
                {isStreaming && autoScan && scanStatus && (
                    <div className={`scan-overlay scan-${scanStatus.quality} ${scanStatus.medicalDetected ? 'medical-detected' : ''}`}>
                        <div className="scan-indicator">
                            {scanStatus.medicalDetected ? '💊' : scanStatus.quality === 'good' ? '✅' : getScanIndicator()}
                        </div>
                        <div className="scan-info">
                            {scanStatus.medicalDetected ? (
                                <>
                                    <span className="scan-medical-name">📦 {scanStatus.detectedName || 'Emballage médical'}</span>
                                    {scanStatus.confidence > 0 && (
                                        <span className="scan-confidence">{scanStatus.confidence} % de correspondance</span>
                                    )}
                                    <span className="scan-message">{scanStatus.message}</span>
                                </>
                            ) : (
                                <>
                                    <span className="scan-words">{scanStatus.detected} mots détectés</span>
                                    {scanStatus.confidence > 0 && (
                                        <span className="scan-confidence">confiance {scanStatus.confidence} %</span>
                                    )}
                                    <span className="scan-message">{scanStatus.message}</span>
                                </>
                            )}
                        </div>
                    </div>
                )}
            </div>

            <div className="camera-controls">
                {!isStreaming && !capturedImage && (
                    <button
                        className="btn btn-primary"
                        onClick={startCamera}
                        disabled={isLoading}
                    >
                        📷 Démarrer la caméra
                    </button>
                )}

                {isStreaming && (
                    <>
                        <button
                            className={`btn ${autoScan ? 'btn-autoscan-active' : 'btn-secondary'}`}
                            onClick={toggleAutoScan}
                        >
                            {autoScan ? '🔄 Scan automatique activé' : '🔄 Activer le scan automatique'}
                        </button>
                        <button
                            className="btn btn-primary capture-btn"
                            onClick={captureImage}
                        >
                            📸 Capturer
                        </button>
                        <button
                            className="btn btn-secondary"
                            onClick={stopCamera}
                        >
                            ✕ Annuler
                        </button>
                    </>
                )}

                {capturedImage && (
                    <>
                        <button
                            className="btn btn-primary"
                            onClick={analyzeImage}
                            disabled={isLoading}
                        >
                            {isLoading ? '⏳ Analyse en cours…' : '🔍 Analyser l’image'}
                        </button>
                        <button
                            className="btn btn-secondary"
                            onClick={retakePhoto}
                            disabled={isLoading}
                        >
                            🔄 Reprendre
                        </button>
                    </>
                )}
            </div>

            <div className="camera-tips">
                <p><strong>💡 Scan automatique :</strong></p>
                <ul>
                    <li>Activez-le pour capturer automatiquement un emballage reconnu.</li>
                    <li>La détection utilise l’OCR et l’analyse complète utilise l’IA.</li>
                    <li>💊 indique qu’un emballage médical a été détecté.</li>
                    <li>✅ indique une qualité de texte suffisante.</li>
                    <li>Gardez le téléphone stable pendant la détection.</li>
                </ul>
            </div>
        </div>
    )
}

export default CameraCapture
