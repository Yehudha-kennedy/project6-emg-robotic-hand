"""Copy exact R3 sources after testing their image objects against the supplied PDF."""
from shared import *
import fitz,shutil
from PIL import Image
def recover(path):
    doc=fitz.open(path)
    out=L/'figures/original'
    out.mkdir(parents=True,exist_ok=True)
    rows=[]
    for n,name,fn,p,ids in [
        ('1a','electrode_volar','flexor.png',2,[185]),('1b','electrode_dorsal','extensor.png',2,[186]),
        ('2','system_architecture','workflow.png',3,[188]),('3','kicad_schematic','schematic_kicad.png',3,[190]),
        ('4','prototype_geometry','posture_geometry.pdf',6,[265,266,267,268]),('5','assembled_prototype','prototype.png',7,[299]),
        ('BG','institutional_background','institutional_background.png',1,[125])]:
        src=R3/'manuscrito/figures'/fn
        dest=out/('fig0'+n+'_'+name+src.suffix) if n!='BG' else L/'figures'/fn
        if n=='4':
            geo=fitz.open(src)
            assert all(s in doc[p-1].get_text() for s in geo[0].get_text().splitlines())
            pixels=[fitz.Pixmap(geo,i[0]).samples for i in geo[0].get_images()]
            assert tuple(geo[0].rect)==tuple(doc[p-1].get_xobjects()[0][3])
        else: pixels=[Image.open(src).convert('RGB').tobytes()]
        assert pixels==[fitz.Pixmap(doc,i).samples for i in ids]
        shutil.copyfile(src,dest)
        for i in ids:
            r=doc[p-1].get_image_rects(i)[0];px=fitz.Pixmap(doc,i)
            rows.append(dict(figure=n,asset=dest.name,source=src.as_posix(),pdf_page=p,object_id=i,method="exact R3 file, RGB verified",
                pixels=f'{px.width}x{px.height}',original_ppi=round(px.width*72/r.width),bbox_pt=' '.join(f'{v:.2f}' for v in r),
                sha256=sha(dest),rgb_sha256=hashlib.sha256(px.samples).hexdigest(),attribution='Gavilanes-Chavez, Guevara Lopez and Rodriguez Moran / Yachay Tech',
                note='vector annotations retained' if n=='4' else 'native resolution'))
    save('figure_manifest',rows,out)
    (out/'SHA256SUMS.txt').write_text(''.join(sha(f)+'  '+f.name+'\n' for f in sorted(out.glob('fig0*'))))
    (out/'FIGURE_PROVENANCE.md').write_text(f"""# Original illustrations

The reference document supplied by the authors has SHA-256 `{sha(Path(path))}`. All six source files for Figures 1 through 5 come verbatim from R3. The two anatomical panels use the original LaTeX labels. All nine decoded RGB arrays agree with the corresponding PDF objects. Figure 4 retains its original vector paths, panel IDs and angle text over four photos. Its PDF page box matches the embedded form. The original schematic is a raster PNG with a mask. Its roughly 161 ppi in the reference limits enlargement.

The manifest gives original image coordinates in PDF points from the upper left and one row per image object. BG is the shared page artwork one directory above. No screenshot, background removal, redraw or resolution enhancement was used. Credit follows the three original authors and institutional artwork. Underlying illustration rights remain with their holders. Run scripts/originals.py with the source PDF as its argument for comparison.
""",encoding='utf8')
    shutil.copyfile(R3/'manuscrito/institutional.tex',L/'institutional.tex')
if __name__=='__main__': recover(sys.argv[1])
