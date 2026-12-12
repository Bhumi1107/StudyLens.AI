"""Local browser interface for StudyLens. Run: python app.py."""
from html import escape
from http.server import BaseHTTPRequestHandler, HTTPServer
import re
from urllib.parse import parse_qs

from studylens import StudyLens, TOPICS, NOTES

LIMIT = 1_000_000
GROUPS = [("keep", "Keep for study"), ("review", "Needs review"),
          ("low_relevance", "Low relevance")]


def render(syllabus="", notes="", results=None, error=""):
    report = ""
    if error:
        report = f'<p role="alert" class="error">{escape(error)}</p>'
    elif results is not None:
        report = '<section><h2>Analysis results</h2><p>Scores measure word similarity, not certainty. Review hidden notes before excluding them.</p>'
        for label, title in GROUPS:
            items = [r for r in results if r["label"] == label]
            opened = " open" if label == "keep" else ""
            report += f'<details{opened}><summary>{title} ({len(items)})</summary>'
            for r in items:
                topic = escape(r["matched_topic"] or "No matching topic")
                terms = escape(", ".join(r["matched_terms"]) or "None")
                report += (f'<article><p>{escape(r["text"])}</p>'
                           f'<small>{r["similarity"]:.1%} similarity | Topic: {topic}<br>Matched words: {terms}</small></article>')
            report += '</details>'
        report += '</section>'
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>StudyLens AI</title>
<style>
*{{box-sizing:border-box}} body{{margin:0;background:#f3f5fa;color:#18233b;font:16px/1.6 system-ui,sans-serif}}
main{{max-width:1000px;margin:auto;padding:28px 18px}} h1{{font-size:clamp(32px,5vw,52px);line-height:1.1;margin:12px 0}}
header{{margin-bottom:24px}} .tag{{color:#4355ad;font-weight:700;font-size:13px;letter-spacing:1px}}
form,section{{background:white;border:1px solid #dce2ef;border-radius:18px;padding:22px;margin:18px 0}}
.fields{{display:grid;grid-template-columns:1fr 1fr;gap:16px}} label{{display:block;font-weight:650}}
textarea{{display:block;width:100%;min-height:240px;resize:vertical;margin:8px 0;padding:12px;border:1px solid #aeb9d1;border-radius:10px;font:inherit;color:inherit}}
button,.link{{display:inline-block;border:0;border-radius:9px;background:#3546a3;color:white;padding:11px 18px;font:inherit;font-weight:600;text-decoration:none;margin:8px 8px 0 0;cursor:pointer}}
.link{{background:#e6eaf5;color:#23356e}} small{{color:#52617a}} details{{border:1px solid #dce2ef;border-radius:10px;margin:12px 0;padding:12px 16px}}
summary{{cursor:pointer;font-weight:700}} article{{border-top:1px solid #e5e8ef;margin-top:12px;padding-top:8px}} article p{{white-space:pre-wrap;margin:6px 0}}
.error{{color:#a51d30}} @media(max-width:650px){{.fields{{grid-template-columns:1fr}}}}
</style></head><body><main><header><div class="tag">STUDYLENS / LOCAL PROTOTYPE</div>
<h1>Study what matters.</h1><p>Compare your notes with your syllabus. Your text stays on this computer.</p></header>
<form method="post" action="/analyze"><div class="fields"><div><label for="syllabus">Your syllabus</label><small>One topic per line</small>
<textarea id="syllabus" name="syllabus" required>{escape(syllabus)}</textarea></div><div><label for="notes">Your study notes</label><small>Separate paragraphs with a blank line</small>
<textarea id="notes" name="notes" required>{escape(notes)}</textarea></div></div>
<button type="submit">Analyze study material</button><a class="link" href="/demo">Load DBMS example</a></form>{report}
<footer><small>Experimental lexical NLP baseline. It never deletes notes or predicts exam questions.</small></footer></main></body></html>'''


class Handler(BaseHTTPRequestHandler):
    def send_page(self, page, status=200):
        data = page.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/":
            self.send_page(render())
        elif self.path == "/demo":
            self.send_page(render("\n".join(TOPICS), "\n\n".join(NOTES), StudyLens(TOPICS).analyze(NOTES)))
        else:
            self.send_error(404)

    def do_POST(self):
        if self.path != "/analyze":
            self.send_error(404)
            return
        syllabus = notes = ""
        try:
            if self.headers.get_content_type() != "application/x-www-form-urlencoded":
                raise ValueError("Unsupported form format.")
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= LIMIT:
                raise ValueError("Input must be between 1 byte and 1 MB.")
            form = parse_qs(self.rfile.read(size).decode("utf-8"), max_num_fields=2)
            syllabus = form.get("syllabus", [""])[0]
            notes = form.get("notes", [""])[0]
            if not notes.strip():
                raise ValueError("Enter some study notes.")
            topics = syllabus.splitlines()
            paragraphs = re.split(r"\n\s*\n", notes.strip())
            if len(topics) > 300 or len(paragraphs) > 1000:
                raise ValueError("Use at most 300 topics and 1000 paragraphs per analysis.")
            self.send_page(render(syllabus, notes, StudyLens(topics).analyze(paragraphs)))
        except (ValueError, UnicodeError) as exc:
            self.send_page(render(syllabus, notes, error=str(exc)), 400)


if __name__ == "__main__":
    print("StudyLens is running at http://127.0.0.1:8000 (Ctrl+C to stop)")
    with HTTPServer(("127.0.0.1", 8000), Handler) as server:
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
