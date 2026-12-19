from whoosh.fields import Schema, TEXT, ID
from whoosh.qparser import MultifieldParser, OrGroup
from whoosh.analysis import StemmingAnalyzer
from whoosh import index, scoring
from sklearn.cluster import KMeans
from sklearn.feature_extraction.text import TfidfVectorizer
from tkinter import *
import os, re, csv, json

BASE = os.path.dirname(os.path.abspath(__file__))
document_dir = os.path.join(BASE, "Directory")
index_dir = os.path.join(BASE, "index")
history_file = os.path.join(BASE, "history_lab.json")
TYPES = {".pdf": "PDF", ".docx": "Word", ".xlsx": "Excel", ".pptx": "PowerPoint", ".csv": "CSV"}

#schema & index creation
sch = Schema(title=TEXT(stored=True, analyzer=StemmingAnalyzer(), spelling=True, field_boost=2.0),
             body=TEXT(stored=True, analyzer=StemmingAnalyzer(), spelling=True),
             filetype=ID(stored=True))
os.makedirs(index_dir, exist_ok=True)
schind = index.create_in(index_dir, sch)

#extract text from a file
def extract(path, ext):
    if ext == ".pdf":
        from pypdf import PdfReader
        return "\n".join(p.extract_text() or "" for p in PdfReader(path).pages)
    if ext == ".docx":
        from docx import Document
        return "\n".join(p.text for p in Document(path).paragraphs)
    if ext == ".xlsx":
        from openpyxl import load_workbook
        wb = load_workbook(path, read_only=True, data_only=True)
        return "\n".join(" ".join(str(v) for v in row if v is not None)
                         for sheet in wb for row in sheet.iter_rows(values_only=True))
    if ext == ".pptx":
        from pptx import Presentation
        return "\n".join(sh.text_frame.text for sl in Presentation(path).slides
                         for sh in sl.shapes if sh.has_text_frame)

#a product CSV gives one document per row
def read_csv(path, name):
    with open(path, encoding="utf-8-sig", errors="ignore", newline="") as f:
        rows = list(csv.reader(f))
    if rows and "name" in rows[0]:
        out = []
        for r in rows[1:]:
            d = dict(zip(rows[0], r))
            text = " | ".join(k + ": " + " ".join(v.split()) for k, v in d.items()
                              if k not in ("", "item_id", "link") and v)
            out.append((d["name"] + " - " + d.get("category", ""), text))
        return out
    return [(name, "\n".join(" ".join(r) for r in rows))]

#add documents
wr = schind.writer()
body = []
title = []
for filename in os.listdir(document_dir):
    file_path = os.path.join(document_dir, filename)
    name, ext = os.path.splitext(filename)
    ext = ext.lower()
    if ext not in TYPES:
        continue
    try:
        docs = read_csv(file_path, name) if ext == ".csv" else [(name, extract(file_path, ext))]
        for title_text, body_text in docs:
            wr.add_document(title=title_text.replace("_", " "), body=body_text, filetype=TYPES[ext])
            body.append(body_text)
            title.append(title_text)
    except Exception as e:
        print("Error processing file", file_path, e)
wr.commit()

#clustering
if len(body) >= 2:
    tfidf = TfidfVectorizer(stop_words="english").fit_transform(body)
    km = KMeans(n_clusters=2, random_state=0, n_init=10).fit(tfidf)
    for i, label in list(enumerate(km.labels_))[:20]:
        print(f"Document: {title[i]} >> Cluster: {label+1}")
else:
    print("need at least 2 documents to cluster")

#search history
def load_history():
    try:
        with open(history_file) as f:
            return json.load(f)
    except Exception:
        return []

def save_history(q):
    h = [q] + [x for x in load_history() if x != q]
    with open(history_file, "w") as f:
        json.dump(h[:10], f)
    show_history()

def show_history():
    history_box.delete(0, END)
    for q in load_history():
        history_box.insert(END, q)

def use_history(event):
    if history_box.curselection():
        q = history_box.get(history_box.curselection())
        searchtxt.delete(0, END)
        searchtxt.insert(0, q)
        search()

def snippet(text, q):
    flat = " ".join(text.split())
    found = [flat.lower().find(w) for w in q.lower().split() if w in flat.lower()]
    start = max(0, min(found) - 60) if found else 0
    return flat[start:start + 200]

#searching
def search(event=None):
    q = searchtxt.get().strip()
    if not q:
        return
    save_history(q)
    choice = mode.get()
    fields = {"title": ["title"], "content": ["body"]}.get(choice, ["title", "body"])
    parser = MultifieldParser(fields, sch, group=OrGroup)
    output.config(state=NORMAL)
    output.delete("1.0", END)
    with schind.searcher(weighting=scoring.BM25F(B=0.75, K1=1.2)) as searcher:
        qe = parser.parse(q)
        results = searcher.search(qe, limit=None)
        #spelling correction
        if not results and choice != "phrase":
            corrector = searcher.correct_query(qe, q)
            if corrector.query != qe:
                output.insert(END, "Showing results for: " + corrector.string + "\n\n")
                q = corrector.string
                results = searcher.search(parser.parse(q), limit=None)
        hits = [x for x in results if file_vars[x["filetype"]].get()]
        if choice == "phrase":
            words = r"\W+".join(map(re.escape, re.findall(r"\w+", q)))
            hits = [x for x in hits if re.search(r"\b" + words + r"\b", x["title"] + "\n" + x["body"], re.I)]
        output.insert(END, f"{len(hits)} result(s), showing up to 30\n\n")
        for x in hits[:30]:
            output.insert(END, x["title"] + "\n", "head")
            output.insert(END, f"File type: {x['filetype']}   Score: {round(x.score, 3)}\n")
            text = snippet(x["body"], q)
            begin = output.index("end-1c")
            output.insert(END, text + "\n\n")
            for w in q.split():
                for m in re.finditer(re.escape(w), text, re.I):
                    output.tag_add("mark", f"{begin}+{m.start()}c", f"{begin}+{m.end()}c")
    output.config(state=DISABLED)

#gui
BLUE, YELLOW = "#0058A3", "#FFDB00"
frame = Tk()
frame.title("IKEA Search Engine (student project)")
frame.geometry("900x650")
frame.configure(bg=BLUE)
logo_path = os.path.join(BASE, "logo.png")
if os.path.exists(logo_path):
    logo = PhotoImage(file=logo_path)
    logo = logo.subsample(max(1, logo.height() // 80))
    Label(frame, image=logo, bg=BLUE).pack(pady=5)
Label(frame, text="IKEA Search", font=("Arial", 24, "bold"), bg=BLUE, fg=YELLOW).pack()
top = Frame(frame, bg=BLUE)
top.pack(pady=8)
searchtxt = Entry(top, width=50, font=("Arial", 13))
searchtxt.pack(side=LEFT, padx=5)
searchtxt.bind("<Return>", search)
Button(top, text="Search", command=search, bg=YELLOW).pack(side=LEFT)

mode = StringVar(value="both")
row = Frame(frame, bg="white")
row.pack(fill=X, padx=10)
for text, value in [("Title and content", "both"), ("Title only", "title"),
                    ("Content only", "content"), ("Exact phrase", "phrase")]:
    Radiobutton(row, text=text, variable=mode, value=value, bg="white").pack(side=LEFT, padx=8)
row2 = Frame(frame, bg="white")
row2.pack(fill=X, padx=10)
file_vars = {}
for t in TYPES.values():
    file_vars[t] = BooleanVar(value=True)
    Checkbutton(row2, text=t, variable=file_vars[t], bg="white").pack(side=LEFT, padx=8)

main = Frame(frame, bg=BLUE)
main.pack(fill=BOTH, expand=True, padx=10, pady=10)
side = Frame(main, bg=BLUE)
side.pack(side=LEFT, fill=Y)
Label(side, text="Search history", bg=BLUE, fg="white").pack()
history_box = Listbox(side, width=22)
history_box.pack(fill=Y, expand=True)
history_box.bind("<<ListboxSelect>>", use_history)
bar = Scrollbar(main)
bar.pack(side=RIGHT, fill=Y)
output = Text(main, wrap=WORD, yscrollcommand=bar.set, state=DISABLED)
output.pack(side=LEFT, fill=BOTH, expand=True, padx=(10, 0))
bar.config(command=output.yview)
output.tag_config("head", font=("Arial", 12, "bold"), foreground=BLUE)
output.tag_config("mark", background=YELLOW)
show_history()
frame.mainloop()
