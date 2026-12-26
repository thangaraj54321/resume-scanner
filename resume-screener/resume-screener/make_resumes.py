import os
from docx import Document
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

base = os.path.dirname(os.path.abspath(__file__))

doc = Document()
doc.add_paragraph("John Doe")
doc.add_paragraph("Email: john@example.com | Phone: 555-123-4567")
doc.add_paragraph("Skills: python, java, sql, react, django, aws, docker, git, rest api")
doc.add_paragraph("Experience: 5 years building web applications with python and django on aws.")
doc.save(os.path.join(base, "test_resume.docx"))

c = canvas.Canvas(os.path.join(base, "test_resume.pdf"), pagesize=letter)
c.drawString(72, 720, "Jane Smith")
c.drawString(72, 700, "Email: jane@example.com | Phone: 555-987-6543")
c.drawString(72, 680, "Skills: python, javascript, react, node.js, express, mongodb, html, css, git")
c.drawString(72, 660, "Experience: Full stack developer with react and node.js experience.")
c.save()

print("resume files created")
