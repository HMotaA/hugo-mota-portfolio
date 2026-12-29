import sys, pypdfium2 as pdfium
pdf = pdfium.PdfDocument(sys.argv[1])
for p in sys.argv[3:]:
    pdf[int(p)-1].render(scale=4.4, grayscale=True).to_pil().save(f"{sys.argv[2]}/p{int(p):03d}.png")
