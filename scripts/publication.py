"""Offline publication build and isolated ZIP verification."""

from shared import *
import fitz, tempfile, subprocess, zipfile, shutil, re

PAPER = "EMG_Robotic_Hand_Manuscript_R4"
SUP = "Supplementary_Material_R4"
ZNAME = PAPER + "_LaTeX.zip"


def sources():
    return sorted(
        f
        for f in L.rglob("*")
        if f.is_file()
        and (
            f.suffix in [".tex", ".bib", ".md", ".png", ".jpeg", ".csv", ".txt"]
            or (f.suffix == ".pdf" and "figures" in f.parts)
        )
        and not f.name.startswith(".")
    )


def render(directory):
    def cmd(*args):
        p = subprocess.run(args, cwd=directory, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        if p.returncode:
            raise RuntimeError(p.stdout.decode(errors="replace")[-2200:])

    def tex(name):
        cmd("pdflatex", "-interaction=nonstopmode", "-halt-on-error", name + ".tex")

    tex("institutional")
    cmd("bibtex", "institutional")
    tex("institutional")
    tex("institutional")
    tex("supplement")
    tex("supplement")
    for stem in ["institutional", "supplement"]:
        log = (directory / (stem + ".log")).read_text(encoding="latin1")
        problems = re.findall(
            r"^.*(?:undefined|Overfull|Missing character|Rerun to get|LaTeX Warning|pdfTeX warning|Font Warning|not found).*$",
            log,
            re.M | re.I,
        )
        assert not problems, problems
    assert "Warning--" not in (directory / "institutional.blg").read_text(encoding="latin1")
    bbl = (directory / "institutional.bbl").read_text(encoding="latin1")
    assert "dOI " not in bbl
    return bbl.count(r"\bibitem")


def verify(pdf, article=True):
    d = fitz.open(pdf)
    expected = pd.read_csv(L / "figures/original/figure_manifest.csv")
    hashes = set()
    bg = expected[expected.figure == "BG"].rgb_sha256.iloc[0]
    pages = []
    known = {}
    for p in d:
        assert abs(p.rect.width - 595.276) < 0.05 and abs(p.rect.height - 841.89) < 0.05
        imgs = p.get_images()
        for obj in imgs:
            n = obj[0]
            if n not in known:
                known[n] = hashlib.sha256(fitz.Pixmap(d, n).samples).hexdigest()
            hashes.add(known[n])
        assert bg in [known[x[0]] for x in imgs]
        words = p.get_text("words")
        assert words
        pages.append(min(w[1] for w in words))
        assert min(w[0] for w in words) > 45 and max(w[2] for w in words) < 551, ("x", p.number)
        assert min(w[1] for w in words) > 76 and max(w[3] for w in words) < 783, ("y", p.number)
    text = "\n".join(p.get_text() for p in d)
    assert not re.search(r"\?\?|Lorem ipsum|TODO|PLACEHOLDER", text, re.I)
    if article:
        assert set(expected.query("r4_use=='published'").rgb_sha256) <= hashes
        assert not set(expected.query("r4_use=='archive'").rgb_sha256) & hashes
        jpg = expected[expected.asset.str.endswith(".jpeg")].iloc[0]
        hits = [(p, x[0]) for p in d for x in p.get_images() if known[x[0]] == jpg.rgb_sha256]
        assert len(hits) == 1
        p, xref = hits[0]
        assert hashlib.sha256(d.xref_stream_raw(xref)).hexdigest() == jpg.sha256
        (rect,) = p.get_image_rects(xref)
        assert abs(rect.width / rect.height - 4 / 3) < 0.0001 and rect.width > 485
        assert rect.x0 > 52 and rect.x1 < 543 and rect.y0 > 80 and rect.y1 < 765
        assert "Fig. 3." in p.get_text() and "documented module interconnections" in p.get_text()
        assert "designed in KiCad" not in text
        for i in range(1, 11):
            assert f"Fig. {i}." in text, i
        for angle in ["A: 37", "B: 22", "C: 13", "D: 3"]:
            assert angle in text
        for term in [
            "Isaac M. Gavilanes-Chavez",
            "Ethan Aaron Guevara Lopez",
            "Yehudhah Kennedy Rodriguez Moran",
            "Biomechanics of Gait",
            "Yachay Tech University, Ecuador",
        ]:
            assert term in text
    return len(d)


def paper():
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        for src in sources():
            dst = work / src.relative_to(L)
            dst.parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(src, dst)
        count = render(work)
        for name, target in [("institutional", PAPER), ("supplement", SUP)]:
            q = work / (name + ".pdf")
            print(name, verify(q, name == "institutional"), "pages")
            shutil.copyfile(q, L / (target + ".pdf"))
            for ext in ["log", "aux", "bbl", "blg"]:
                f = work / (name + "." + ext)
                if f.exists():
                    shutil.copyfile(f, TMP / f.name)
        print(count, "references")


def fingerprint(p):
    d = fitz.open(p)
    return [hashlib.sha256(x.get_pixmap(matrix=fitz.Matrix(1.35, 1.35)).samples).hexdigest() for x in d]


def package():
    out = TMP / ZNAME
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for src in sources() + [L / (a + ".pdf") for a in [PAPER, SUP]]:
            if src.suffix in [".tex", ".md", ".bib"]:
                assert not re.search(r"[A-Z]:[\\/]|/Users/|/home/", src.read_text(encoding="utf8"))
            z.write(src, src.relative_to(L).as_posix())
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        with zipfile.ZipFile(out) as z:
            assert z.testzip() is None
            z.extractall(work)
        refs = render(work)
        counts = {}
        for name, target in [("institutional", PAPER), ("supplement", SUP)]:
            q = work / (name + ".pdf")
            counts[name] = verify(q, name == "institutional")
            assert fingerprint(q) == fingerprint(work / (target + ".pdf"))
            shutil.copyfile(work / (name + ".log"), TMP / ("clean_" + name + ".log"))
        report = dict(
            archive=out.name,
            sha256=sha(out),
            pages=counts,
            refs=refs,
            clean_build=True,
            render_equality=True,
            toolchain=subprocess.check_output(["pdflatex", "--version"], text=True).splitlines()[0],
        )
        (TMP / "zip_check.json").write_text(json.dumps(report, indent=2))
        print(report)


if __name__ == "__main__":
    if sys.argv[1] == "paper":
        paper()
    elif sys.argv[1] == "package":
        package()
