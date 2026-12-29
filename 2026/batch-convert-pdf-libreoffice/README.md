# Batch conversion to PDF on Linux

[Read the article](https://www.oooninja.com/2026/12/batch-convert-pdf-libreoffice/)

Both programs require Python 3, LibreOffice, and qpdf on your PATH. The article used Python 3.14, LibreOffice 26.2.7.3, and qpdf 12.3.2 on Ubuntu 26.04.1 LTS. Run the examples from this directory with trusted documents.

## Convert a folder

```sh
python3 batch_pdf.py reports pdfs >conversion.log 2>&1
```

Put your documents in `reports`. Install the LibreOffice applications for the formats you use. The converter checks each PDF, skips conflicting names, and never replaces an existing PDF. It uses hard links in the output folder. A nonzero exit status means you should check the log, even if some PDFs succeeded.

## Repeat the benchmark

```sh
python3 benchmark.py ODF_text_reference_v3.odt >my-timings.csv
```

Use the [original 2008 test document](ODF_text_reference_v3.odt) or substitute another local ODT. The script makes eight temporary copies, warms up two LibreOffice profiles, and times three methods in rotating order for six rounds. Each round exports 24 PDFs. After timing, qpdf checks the files and compares each page count with the warm-up export. Medians go to standard error. Use `--rounds 1` for a quick check.

[The published timings](timings.csv) are elapsed seconds rounded to milliseconds. The test used a Ryzen 7 4800U and the 16-page OOoNinja reference file `ODF_text_reference_v3.odt` from 2008. Its SHA-256 digest is `bb117a50a8bee10d27ac3a9c456ab879d2cbf4766172eb56ae9869268cad2d92`. You can compare the methods on your own document, though files, fonts, software, and hardware all affect the results.

## Original document credits

Andrew Ziem created the reference document in 2008. This copy is unchanged. It credits Nicu for the PNG and [Frank da Cruz’s UTF-8 Sampler](https://www.columbia.edu/~fdc/utf8.html#glass) for the multilingual “I Can Eat Glass” section. The document notes that the sampler section may fall outside the GPLv3 terms.
