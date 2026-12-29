import sys, pypdfium2 as pdfium
pdf = pdfium.PdfDocument(sys.argv[1])
for i in range(len(pdf)):
    pdf[i].render(scale=2.2, grayscale=True).to_pil().save(f"{sys.argv[2]}/p{i+1:03d}.png")
