from flask import Flask, request, jsonify, render_template_string
from flask_cors import CORS
import pandas as pd
import os
import traceback

app = Flask(__name__)
CORS(app)

# Konfigurasi
DATA_FOLDER = 'data'
DEFAULT_CSV = 'datawarga_jakarta_timur_539.csv'

# Global variable untuk menyimpan data
df = None

def load_csv_data():
    """Load CSV data dari file default"""
    global df
    try:
        filepath = os.path.join(DATA_FOLDER, DEFAULT_CSV)
        if not os.path.exists(filepath):
            print(f"❌ File tidak ditemukan: {filepath}")
            return False
            
        # Coba encoding yang berbeda
        encodings = ['utf-8', 'latin-1', 'cp1252', 'iso-8859-1']
        for encoding in encodings:
            try:
                # Gunakan dtype=str untuk NIK agar tidak hilang leading zeros
                df = pd.read_csv(filepath, encoding=encoding, sep=';', dtype={'NIK': str})
                print(f"✅ CSV berhasil dimuat dengan encoding: {encoding}")
                print(f"📊 Jumlah baris: {len(df)}")
                print(f"📋 Kolom: {list(df.columns)}")
                
                # Debug: tampilkan sample NIK
                if 'NIK' in df.columns:
                    print(f"🆔 Sample NIK: {df['NIK'].head().tolist()}")
                
                clean_data()
                return True
            except UnicodeDecodeError:
                continue
        return False
    except Exception as e:
        print(f"❌ Error loading CSV: {str(e)}")
        return False

def clean_data():
    """Membersihkan data dan menangani nilai kosong"""
    global df
    if df is not None:
        # Mengisi nilai kosong dengan string kosong
        df = df.fillna('')
        
        # Khusus untuk kolom NIK, pastikan format string dan bersihkan
        if 'NIK' in df.columns:
            # Konversi ke string dan hapus .0 jika ada
            df['NIK'] = df['NIK'].astype(str).str.replace('.0', '', regex=False).str.strip()
            print(f"🔧 NIK setelah cleaning: {df['NIK'].head().tolist()}")
        
        # Mengkonversi semua kolom lain ke string untuk pencarian yang konsisten
        for col in df.columns:
            if col != 'NIK':  # NIK sudah dihandle di atas
                df[col] = df[col].astype(str)

def search_by_nik(nik):
    """Mencari data berdasarkan NIK dengan multiple matching strategies"""
    if df is None:
        return None
    
    # Clean input NIK
    nik_clean = str(nik).strip()
    
    # Strategy 1: Exact match
    result = df[df['NIK'].astype(str).str.strip() == nik_clean]
    if not result.empty:
        print(f"🎯 Found with exact match: {nik_clean}")
        return result.iloc[0].to_dict()
    
    # Strategy 2: Partial match (contains)
    result = df[df['NIK'].astype(str).str.strip().str.contains(nik_clean, na=False)]
    if not result.empty:
        print(f"🎯 Found with partial match: {nik_clean}")
        return result.iloc[0].to_dict()
    
    # Strategy 3: Remove decimal point if exists
    result = df[df['NIK'].astype(str).str.replace('.0', '', regex=False).str.strip() == nik_clean]
    if not result.empty:
        print(f"🎯 Found after removing .0: {nik_clean}")
        return result.iloc[0].to_dict()
    
    # Strategy 4: Try with leading zeros
    if len(nik_clean) < 16:
        nik_padded = nik_clean.zfill(16)
        result = df[df['NIK'].astype(str).str.strip() == nik_padded]
        if not result.empty:
            print(f"🎯 Found with zero padding: {nik_padded}")
            return result.iloc[0].to_dict()
    
    print(f"❌ NIK not found: {nik_clean}")
    return None

def search_by_name(name):
    """Mencari data berdasarkan nama (partial match)"""
    if df is None:
        return []
    
    # Mencari nama yang mengandung kata kunci (case insensitive)
    mask = df['Nama'].str.contains(name, case=False, na=False)
    results = df[mask]
    
    if not results.empty:
        return results.to_dict('records')
    return []

# Simplified HTML template with cleaner UI
SIMPLE_HTML = '''
<!DOCTYPE html>
<html lang="id">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Data Warga Jakarta Timur</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: #f5f7fa;
            color: #333;
            line-height: 1.6;
        }
        
        .container {
            max-width: 900px;
            margin: 0 auto;
            padding: 20px;
        }
        
        /* Header */
        .header {
            text-align: center;
            margin-bottom: 40px;
            padding: 30px 0;
        }
        
        .header h1 {
            color: #2c5aa0;
            font-size: 2.2rem;
            margin-bottom: 10px;
        }
        
        .header p {
            color: #666;
            font-size: 1.1rem;
        }
        
        .status {
            display: inline-block;
            background: #d4edda;
            color: #155724;
            padding: 5px 15px;
            border-radius: 20px;
            font-size: 0.9rem;
            margin-top: 10px;
        }
        
        /* Search Form */
        .search-box {
            background: white;
            border-radius: 10px;
            padding: 30px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            margin-bottom: 30px;
        }
        
        .search-tabs {
            display: flex;
            margin-bottom: 25px;
            border-bottom: 2px solid #eee;
        }
        
        .tab-btn {
            flex: 1;
            padding: 15px 20px;
            background: none;
            border: none;
            cursor: pointer;
            font-size: 1rem;
            color: #666;
            border-bottom: 3px solid transparent;
            transition: all 0.3s;
        }
        
        .tab-btn.active {
            color: #2c5aa0;
            border-bottom-color: #2c5aa0;
            font-weight: 600;
        }
        
        .search-form {
            display: none;
        }
        
        .search-form.active {
            display: block;
        }
        
        .form-group {
            margin-bottom: 20px;
        }
        
        .form-label {
            display: block;
            margin-bottom: 8px;
            font-weight: 500;
            color: #333;
        }
        
        .form-input {
            width: 100%;
            padding: 15px;
            border: 2px solid #ddd;
            border-radius: 8px;
            font-size: 1rem;
            transition: border-color 0.3s;
        }
        
        .form-input:focus {
            outline: none;
            border-color: #2c5aa0;
            box-shadow: 0 0 0 3px rgba(44, 90, 160, 0.1);
        }
        
        .search-btn {
            width: 100%;
            padding: 15px;
            background: #2c5aa0;
            color: white;
            border: none;
            border-radius: 8px;
            font-size: 1.1rem;
            font-weight: 600;
            cursor: pointer;
            transition: background 0.3s;
        }
        
        .search-btn:hover {
            background: #1e3f73;
        }
        
        .search-btn:disabled {
            background: #ccc;
            cursor: not-allowed;
        }
        
        /* Results */
        .results {
            display: none;
        }
        
        .results-header {
            background: white;
            padding: 20px;
            border-radius: 10px;
            margin-bottom: 20px;
            box-shadow: 0 2px 5px rgba(0,0,0,0.1);
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        
        .result-info {
            color: #28a745;
            font-weight: 600;
        }
        
        .close-btn {
            background: #dc3545;
            color: white;
            border: none;
            padding: 8px 16px;
            border-radius: 5px;
            cursor: pointer;
        }
        
        /* Result Card - Simplified */
        .result-card {
            background: white;
            border-radius: 10px;
            padding: 25px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            margin-bottom: 20px;
        }
        
        .person-header {
            border-bottom: 2px solid #eee;
            padding-bottom: 15px;
            margin-bottom: 20px;
        }
        
        .person-name {
            font-size: 1.5rem;
            color: #2c5aa0;
            font-weight: 600;
            margin-bottom: 5px;
        }
        
        .person-nik {
            color: #666;
            font-family: monospace;
            font-size: 1.1rem;
        }
        
        .info-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
        }
        
        .info-item {
            display: flex;
            flex-direction: column;
            padding: 15px 0;
            border-bottom: 1px solid #f0f0f0;
        }
        
        .info-item:last-child {
            border-bottom: none;
        }
        
        .info-label {
            font-size: 0.9rem;
            color: #666;
            margin-bottom: 5px;
        }
        
        .info-value {
            font-weight: 500;
            color: #333;
        }
        
        .info-value.empty {
            color: #999;
            font-style: italic;
        }
        
        /* Error */
        .error {
            background: #f8d7da;
            color: #721c24;
            padding: 20px;
            border-radius: 8px;
            text-align: center;
            margin-bottom: 20px;
        }
        
        /* Loading */
        .loading {
            text-align: center;
            padding: 20px;
            color: #666;
        }
        
        .spinner {
            display: inline-block;
            width: 20px;
            height: 20px;
            border: 3px solid #f3f3f3;
            border-top: 3px solid #2c5aa0;
            border-radius: 50%;
            animation: spin 1s linear infinite;
            margin-right: 10px;
        }
        
        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }
        
        /* Responsive */
        @media (max-width: 768px) {
            .container {
                padding: 15px;
            }
            
            .header h1 {
                font-size: 1.8rem;
            }
            
            .search-box {
                padding: 20px;
            }
            
            .info-grid {
                grid-template-columns: 1fr;
                gap: 10px;
            }
        }
    </style>
</head>
<body>
    <div class="container">
        <!-- Header -->
        <div class="header">
            <h1>Data Warga Jakarta Timur</h1>
            <p>Sistem Pencarian Data Penduduk</p>
            <div class="status" id="status">System Ready</div>
        </div>

        <!-- Search Box -->
        <div class="search-box">
            <!-- Tabs -->
            <div class="search-tabs">
                <button class="tab-btn active" onclick="switchTab('nik')">Cari dengan NIK</button>
                <button class="tab-btn" onclick="switchTab('nama')">Cari dengan Nama</button>
            </div>

            <!-- NIK Search Form -->
            <form id="nikForm" class="search-form active">
                <div class="form-group">
                    <label class="form-label">Nomor Induk Kependudukan (NIK)</label>
                    <input type="text" id="nikInput" class="form-input" placeholder="Masukkan 16 digit NIK" maxlength="16">
                </div>
                <button type="submit" class="search-btn">Cari Data</button>
            </form>

            <!-- Name Search Form -->
            <form id="namaForm" class="search-form">
                <div class="form-group">
                    <label class="form-label">Nama Lengkap</label>
                    <input type="text" id="namaInput" class="form-input" placeholder="Masukkan nama lengkap atau sebagian">
                </div>
                <button type="submit" class="search-btn">Cari Data</button>
            </form>
        </div>

        <!-- Results -->
        <div id="results" class="results">
            <!-- Results will be inserted here -->
        </div>
    </div>

    <script>
        let currentTab = 'nik';
        let isLoading = false;

        // Initialize
        document.addEventListener('DOMContentLoaded', function() {
            setupEventListeners();
            checkStatus();
        });

        function setupEventListeners() {
            document.getElementById('nikForm').addEventListener('submit', handleNikSearch);
            document.getElementById('namaForm').addEventListener('submit', handleNamaSearch);
            
            // Only allow numbers for NIK input
            document.getElementById('nikInput').addEventListener('input', function(e) {
                this.value = this.value.replace(/[^0-9]/g, '');
            });
        }

        function switchTab(tab) {
            currentTab = tab;
            
            // Update tab buttons
            document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
            event.target.classList.add('active');
            
            // Update forms
            document.querySelectorAll('.search-form').forEach(form => form.classList.remove('active'));
            document.getElementById(tab + 'Form').classList.add('active');
            
            // Clear results
            hideResults();
            
            // Focus input
            setTimeout(() => {
                document.getElementById(tab + 'Input').focus();
            }, 100);
        }

        function handleNikSearch(e) {
            e.preventDefault();
            const nik = document.getElementById('nikInput').value.trim();
            
            if (!nik) {
                showError('NIK tidak boleh kosong');
                return;
            }
            
            if (nik.length !== 16) {
                showError('NIK harus 16 digit');
                return;
            }
            
            searchData('nik', nik);
        }

        function handleNamaSearch(e) {
            e.preventDefault();
            const nama = document.getElementById('namaInput').value.trim();
            
            if (!nama) {
                showError('Nama tidak boleh kosong');
                return;
            }
            
            if (nama.length < 3) {
                showError('Nama minimal 3 karakter');
                return;
            }
            
            searchData('nama', nama);
        }

        function searchData(type, query) {
            if (isLoading) return;
            
            isLoading = true;
            showLoading();
            
            fetch(`/api/search/${type}/${encodeURIComponent(query)}`)
                .then(response => response.json())
                .then(data => {
                    isLoading = false;
                    
                    if (data.success) {
                        showResults(data, type, query);
                    } else {
                        showError(data.message || 'Data tidak ditemukan');
                    }
                })
                .catch(error => {
                    isLoading = false;
                    console.error('Error:', error);
                    showError('Terjadi kesalahan. Silakan coba lagi.');
                });
        }

        function showLoading() {
            const results = document.getElementById('results');
            results.innerHTML = `
                <div class="loading">
                    <div class="spinner"></div>
                    Mencari data...
                </div>
            `;
            results.style.display = 'block';
        }

        function showResults(data, searchType, query) {
            const results = document.getElementById('results');
            const isMultiple = Array.isArray(data.data);
            const resultCount = isMultiple ? data.data.length : 1;
            
            let html = `
                <div class="results-header">
                    <div class="result-info">✓ Ditemukan ${resultCount} data untuk "${query}"</div>
                    <button class="close-btn" onclick="hideResults()">Tutup</button>
                </div>
            `;
            
            if (isMultiple) {
                data.data.forEach((item, index) => {
                    html += createResultCard(item, index + 1);
                });
            } else {
                html += createResultCard(data.data, 1);
            }
            
            results.innerHTML = html;
            results.style.display = 'block';
            
            // Clear input
            document.getElementById(searchType + 'Input').value = '';
            
            // Scroll to results
            results.scrollIntoView({ behavior: 'smooth' });
        }

        function createResultCard(data, index) {
            // Field icons mapping
            const fieldIcons = {
                'NIK': '🆔',
                'IDKK': '👨‍👩‍👧‍👦',
                'Nama': '👤',
                'Jenis Kelamin': '⚧️',
                'Tempat Lahir': '🏙️',
                'Tanggal Lahir': '📅',
                'Pekerjaan': '💼',
                'Umur': '🎂',
                'No HP': '📱',
                'Email': '📧',
                'Pendidikan': '🎓',
                'NIK Ayah': '👨',
                'Nama Ayah': '👨‍👦',
                'NIK Ibu': '👩',
                'Nama Ibu': '👩‍👦',
                'Status Rumah': '🏠',
                'Penghasilan': '💰',
                'Agama': '🕌',
                'Gol Darah': '🩸',
                'Status Kawin': '💍',
                'Status Hub Dalam Keluarga': '👨‍👩‍👧‍👦',
                'Kelainan Fisik': '♿',
                'Alamat Domisili': '📍',
                'RT Domisili': '🏘️',
                'RW Domisili': '🏘️',
                'Kelurahan Domisili': '🏛️',
                'Kecamatan Domisili': '🏛️',
                'Kab/Kota Domisili': '🏙️',
                'Provinsi Domisili': '🗺️',
                'Alamat KTP': '📍',
                'RT KTP': '🏘️',
                'RW KTP': '🏘️',
                'Kelurahan KTP': '🏛️',
                'Kecamatan KTP': '🏛️',
                'Kab/Kota KTP': '🏙️',
                'Provinsi KTP': '🗺️',
                'Status DKI': '📋',
                'Kewarganegaraan': '🇮🇩',
                'Kebangsaan': '🌍'
            };
            
            const displayData = {};
            
            // Process data and keep with emoji icons
            Object.entries(data).forEach(([key, value]) => {
                const cleanKey = key.replace(/[🆔👤⚧️🏙️📅💼🎂📱📧🎓👨👩👨‍👦👩‍👦🏠💰🕌🩸💍👨‍👩‍👧‍👦♿📍🏘️🏛️🗺️📋🇮🇩🌍📝]/g, '').trim();
                displayData[cleanKey] = value || 'Tidak tersedia';
            });
            
            // Important fields to show prominently
            const nama = displayData['Nama'] || 'Tidak diketahui';
            const nik = displayData['NIK'] || 'Tidak diketahui';
            
            let html = `
                <div class="result-card">
                    <div class="person-header">
                        <div class="person-name">👤 ${nama}</div>
                        <div class="person-nik">🆔 NIK: ${nik}</div>
                    </div>
                    
                    <div class="info-grid">
            `;
            
            // All fields to display with complete information
            const allFields = [
                'IDKK', 'Jenis Kelamin', 'Tempat Lahir', 'Tanggal Lahir', 'Umur',
                'Agama', 'Gol Darah', 'Status Kawin', 'Status Hub Dalam Keluarga',
                'Pekerjaan', 'Pendidikan', 'Penghasilan', 'No HP', 'Email',
                'NIK Ayah', 'Nama Ayah', 'NIK Ibu', 'Nama Ibu',
                'Status Rumah', 'Kelainan Fisik', 'Alamat Domisili', 'RT Domisili', 
                'RW Domisili', 'Kelurahan Domisili', 'Kecamatan Domisili', 
                'Kab/Kota Domisili', 'Provinsi Domisili', 'Alamat KTP', 'RT KTP', 
                'RW KTP', 'Kelurahan KTP', 'Kecamatan KTP', 'Kab/Kota KTP', 
                'Provinsi KTP', 'Status DKI', 'Kewarganegaraan', 'Kebangsaan'
            ];
            
            allFields.forEach(field => {
                const value = displayData[field];
                const displayValue = (value && value !== 'Tidak tersedia' && value !== '' && value !== '-') ? value : 'Tidak tersedia';
                const isEmpty = !value || value === 'Tidak tersedia' || value === '' || value === '-';
                const icon = fieldIcons[field] || '📝';
                
                html += `
                    <div class="info-item">
                        <div class="info-label">${icon} ${field}</div>
                        <div class="info-value ${isEmpty ? 'empty' : ''}">${displayValue}</div>
                    </div>
                `;
            });
            
            html += `
                    </div>
                </div>
            `;
            
            return html;
        }

        function showError(message) {
            const results = document.getElementById('results');
            results.innerHTML = `<div class="error">❌ ${message}</div>`;
            results.style.display = 'block';
            
            setTimeout(hideResults, 5000);
        }

        function hideResults() {
            document.getElementById('results').style.display = 'none';
        }

        function checkStatus() {
            fetch('/api/status')
                .then(response => response.json())
                .then(data => {
                    const status = document.getElementById('status');
                    if (data.data_loaded && data.total_records > 0) {
                        status.textContent = `Ready • ${data.total_records.toLocaleString()} Data`;
                        status.style.background = '#d4edda';
                        status.style.color = '#155724';
                    } else {
                        status.textContent = 'No Data Available';
                        status.style.background = '#f8d7da';
                        status.style.color = '#721c24';
                    }
                })
                .catch(() => {
                    const status = document.getElementById('status');
                    status.textContent = 'Connection Error';
                    status.style.background = '#fff3cd';
                    status.style.color = '#856404';
                });
        }
    </script>
</body>
</html>
'''

@app.route('/')
def index():
    """Halaman utama dengan simplified UI interface"""
    return render_template_string(SIMPLE_HTML)

@app.route('/api/search/nik/<nik>')
def api_search_nik(nik):
    """API endpoint untuk pencarian berdasarkan NIK"""
    try:
        if df is None:
            return jsonify({'success': False, 'error': 'Database not loaded'}), 500
        
        result = search_by_nik(nik)
        if result:
            return jsonify({
                'success': True,
                'data': result,
                'total': 1,
                'search_type': 'nik',
                'query': nik
            })
        else:
            return jsonify({
                'success': False,
                'message': 'NIK tidak ditemukan dalam database',
                'total': 0,
                'search_type': 'nik',
                'query': nik
            }), 404
    
    except Exception as e:
        print(f"❌ Error in api_search_nik: {str(e)}")
        return jsonify({'success': False, 'error': f'Server error: {str(e)}'}), 500

@app.route('/api/search/nama/<nama>')
def api_search_nama(nama):
    """API endpoint untuk pencarian berdasarkan nama"""
    try:
        if df is None:
            return jsonify({'success': False, 'error': 'Database not loaded'}), 500
        
        results = search_by_name(nama)
        if results:
            return jsonify({
                'success': True,
                'data': results,
                'total': len(results),
                'search_type': 'nama',
                'query': nama
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Nama tidak ditemukan dalam database',
                'total': 0,
                'search_type': 'nama',
                'query': nama
            }), 404
    
    except Exception as e:
        print(f"❌ Error in api_search_nama: {str(e)}")
        return jsonify({'success': False, 'error': f'Server error: {str(e)}'}), 500

@app.route('/api/status')
def api_status():
    """Cek status API dan data"""
    try:
        return jsonify({
            'status': 'active',
            'data_loaded': df is not None,
            'total_records': len(df) if df is not None else 0,
            'columns': list(df.columns) if df is not None else [],
            'system': 'Jakarta Timur Data Portal v3.1 - Simplified'
        })
    except Exception as e:
        print(f"❌ Error in api_status: {str(e)}")
        return jsonify({'error': f'Server error: {str(e)}'}), 500

@app.route('/api/debug/nik')
def debug_nik():
    """Debug endpoint untuk melihat format NIK di database"""
    try:
        if df is None:
            return jsonify({'error': 'Data belum dimuat'}), 400
        
        # Ambil sample NIK
        sample_niks = df['NIK'].head(10).tolist() if 'NIK' in df.columns else []
        
        return jsonify({
            'total_records': len(df),
            'nik_column_exists': 'NIK' in df.columns,
            'sample_niks': sample_niks,
            'nik_data_types': str(df['NIK'].dtype) if 'NIK' in df.columns else 'N/A',
            'columns': list(df.columns)
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    try:
        print("\n" + "="*60)
        print("🚀 INITIALIZING JAKARTA TIMUR DATA PORTAL - SIMPLIFIED")
        print("="*60)
        
        # Membuat folder data jika belum ada
        os.makedirs(DATA_FOLDER, exist_ok=True)
        print(f"📁 Data folder: {DATA_FOLDER}")
        
        # Load data default
        print(f"📂 Loading default dataset: {DEFAULT_CSV}")
        if load_csv_data():
            print("✅ DATABASE LOADED SUCCESSFULLY!")
            print(f"📊 Total Records: {len(df)}")
            print(f"📋 Available Columns: {len(df.columns)}")
        else:
            print("❌ FAILED TO LOAD DATABASE!")
            print(f"⚠️  Please ensure {DEFAULT_CSV} exists in {DATA_FOLDER} folder")
        
        print("\n" + "="*60)
        print("🌐 DATA PORTAL SERVER STARTING...")
        print("="*60)
        print("🏠 Web Portal: http://127.0.0.1:5000")
        print("📋 Available API Endpoints:")
        print("   🆔 Search by NIK: http://127.0.0.1:5000/api/search/nik/{nik}")
        print("   👤 Search by Name: http://127.0.0.1:5000/api/search/nama/{name}")
        print("   📊 System Status: http://127.0.0.1:5000/api/status")
        print("   🐛 Debug NIK: http://127.0.0.1:5000/api/debug/nik")
        print("="*60)
        print("🎯 Ready for data queries...")
        print("="*60)
        
        app.run(debug=True, host='0.0.0.0', port=5000)
        
    except ImportError as e:
        print(f"❌ IMPORT ERROR: Required libraries not installed!")
        print(f"📝 Details: {str(e)}")
        print("\n🔧 SOLUTION: Install required libraries:")
        print("   pip install flask flask-cors pandas")
        
    except FileNotFoundError as e:
        print(f"❌ FILE ERROR: {str(e)}")
        print(f"\n🔧 SOLUTION: Ensure {DEFAULT_CSV} exists in {DATA_FOLDER} folder")
        
    except Exception as e:
        print(f"❌ UNEXPECTED ERROR: {str(e)}")
        print("\n🛠 ERROR DETAILS:")
        traceback.print_exc()
        
        print(f"\n🔧 TROUBLESHOOTING STEPS:")
        print("1. Ensure all libraries are installed:")
        print("   pip install flask flask-cors pandas")
        print("2. Ensure Python version 3.6+")
        print(f"3. Ensure {DEFAULT_CSV} file exists in {DATA_FOLDER} folder")
        print("4. Check if port 5000 is available")
        print("5. Run with administrator/sudo privileges if needed")