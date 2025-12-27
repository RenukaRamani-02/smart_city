from http.server import BaseHTTPRequestHandler, HTTPServer
from dotenv import load_dotenv
from email.message import EmailMessage
from cgi import FieldStorage
import os, csv, random, smtplib, urllib.parse

# Load environment variables
load_dotenv()

EMAIL = os.getenv("EMAIL_ADDRESS")
PASSWORD = os.getenv("EMAIL_PASSWORD")

UPLOAD_DIR = "uploads"
CSV_FILE = "issues.csv"

# Create uploads folder if not exists
os.makedirs(UPLOAD_DIR, exist_ok=True)

class Handler(BaseHTTPRequestHandler):

    def do_GET(self):
        path = self.path.split("?")[0]

        files = {
            "/": "index.html",
            "/index.html": "index.html",
            "/style.css": "style.css",
            "/success.html": "success.html",
            "/bg.jpg": "bg.jpg"
        }

        if path in files:
            self.send_response(200)

            if path.endswith(".css"):
                self.send_header("Content-Type", "text/css")
            elif path.endswith(".jpg"):
                self.send_header("Content-Type", "image/jpeg")
            else:
                self.send_header("Content-Type", "text/html")

            self.end_headers()

            with open(files[path], "rb") as f:
                self.wfile.write(f.read())
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        if self.path == "/submit":
            form = FieldStorage(
                fp=self.rfile,
                headers=self.headers,
                environ={"REQUEST_METHOD": "POST"}
            )

            ref_id = "SC" + str(random.randint(10000, 99999))

            # Save uploaded image
            image = form["image"]
            image_path = os.path.join(UPLOAD_DIR, f"{ref_id}_{image.filename}")
            with open(image_path, "wb") as f:
                f.write(image.file.read())

            # Save details to CSV
            file_exists = os.path.exists(CSV_FILE)
            with open(CSV_FILE, "a", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                if not file_exists:
                    writer.writerow([
                        "Reference ID", "Name", "Email", "City",
                        "Area", "Street", "Issue",
                        "Description", "Image Path"
                    ])
                writer.writerow([
                    ref_id,
                    form.getvalue("name"),
                    form.getvalue("email"),
                    form.getvalue("city"),
                    form.getvalue("area"),
                    form.getvalue("street"),
                    form.getvalue("issue"),
                    form.getvalue("description"),
                    image_path
                ])

            # Send confirmation email
            msg = EmailMessage()
            msg["From"] = EMAIL
            msg["To"] = form.getvalue("email")
            msg["Subject"] = f"Issue Submitted Successfully | {ref_id}"
            msg.set_content(
                f"Dear {form.getvalue('name')},\n\n"
                f"Thank you for reporting the issue through the Smart City Issue Reporting System.\n\n"
                f"Your complaint has been registered successfully.\n\n"
                f"Reference ID: {ref_id}\n\n"
                f"Our team will review the issue and take appropriate action.\n\n"
                f"Regards,\n"
                f"Smart City Issue Reporting Team"
            )

            with smtplib.SMTP_SSL("smtp.gmail.com", 465) as s:
                s.login(EMAIL, PASSWORD)
                s.send_message(msg)

            # Redirect to success page
            self.send_response(303)
            self.send_header(
                "Location",
                f"/success.html?ref={urllib.parse.quote(ref_id)}"
            )
            self.end_headers()


print("Server running at http://localhost:8000")
HTTPServer(("localhost", 8000), Handler).serve_forever()
