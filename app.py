import os
import uuid
import zipfile
import shutil
import csv
from flask import Flask, request, render_template, send_from_directory, flash, redirect, url_for

# Import the main analysis function from your metrics package
from metrics.analyzer import analyze_project

app = Flask(__name__)
app.secret_key = 'supersecretkey'  # Needed for flashing messages

# --- Configuration ---
UPLOAD_FOLDER = 'uploads'
OUTPUT_FOLDER = 'outputs'
ALLOWED_EXTENSIONS = {'zip'}

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['OUTPUT_FOLDER'] = OUTPUT_FOLDER

# --- Helper Functions ---
def allowed_file(filename):
    """Checks if the uploaded file has a .zip extension."""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def create_csv_from_dict(data_dict, filename):
    """Creates a CSV file from a dictionary of metrics."""
    filepath = os.path.join(app.config['OUTPUT_FOLDER'], filename)
    with open(filepath, 'w', newline='') as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(['Metric', 'Value'])  # Header
        for key, value in data_dict.items():
            # Format floats to 2 decimal places for consistency
            formatted_value = f"{value:.2f}" if isinstance(value, float) else value
            writer.writerow([key, formatted_value])
    return filename

# --- Main Application Routes ---
@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        if 'zipfile' not in request.files:
            flash('No file part')
            return redirect(request.url)

        file = request.files['zipfile']
        if file.filename == '':
            flash('No selected file')
            return redirect(request.url)

        if file and allowed_file(file.filename):
            # Create a unique session directory to handle concurrent users
            session_id = str(uuid.uuid4())
            upload_path = os.path.join(app.config['UPLOAD_FOLDER'], session_id)
            extract_path = os.path.join(upload_path, 'extracted')
            os.makedirs(extract_path, exist_ok=True)

            zip_location = os.path.join(upload_path, file.filename)
            file.save(zip_location)

            # --- Unzip and Analyze ---
            try:
                with zipfile.ZipFile(zip_location, 'r') as zip_ref:
                    zip_ref.extractall(extract_path)

                # Run the analysis on the extracted directory
                # The analyzer will look for a 'src' folder, common in projects.
                # If not found, it analyzes the root.
                analysis_dir = extract_path
                
                # Check for a single-directory-in-zip scenario
                extracted_items = os.listdir(extract_path)
                if len(extracted_items) == 1 and os.path.isdir(os.path.join(extract_path, extracted_items[0])):
                    analysis_dir = os.path.join(extract_path, extracted_items[0])

                # Prioritize 'src' folder if it exists
                if os.path.isdir(os.path.join(analysis_dir, 'src')):
                    analysis_dir = os.path.join(analysis_dir, 'src')

                all_metrics = analyze_project(analysis_dir)

                if not all_metrics:
                    flash('Analysis failed. No source files found or an error occurred.')
                    return redirect(request.url)

                # --- Generate CSV files ---
                os.makedirs(app.config['OUTPUT_FOLDER'], exist_ok=True)
                csv_files = {}
                for key, data in all_metrics.items():
                    if data:
                        csv_filename = f"{key}_metrics_{session_id[:8]}.csv"
                        create_csv_from_dict(data, csv_filename)
                        csv_files[key] = csv_filename

                # Clean up the uploaded zip and extracted folder
                shutil.rmtree(upload_path)

                return render_template('results.html', metrics=all_metrics, csv_files=csv_files)

            except Exception as e:
                flash(f'An error occurred during processing: {e}')
                # Clean up in case of error
                if os.path.exists(upload_path):
                    shutil.rmtree(upload_path)
                return redirect(request.url)

    return render_template('index.html')


@app.route('/download/<filename>')
def download_file(filename):
    """Serves the generated CSV files for download."""
    return send_from_directory(app.config['OUTPUT_FOLDER'], filename, as_attachment=True)


if __name__ == '__main__':
    # Ensure necessary folders exist
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    os.makedirs(OUTPUT_FOLDER, exist_ok=True)
    app.run(debug=True)