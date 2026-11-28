import nbformat, re
src = open("analysis.py").read()
parts = re.split(r"^# %%(.*)$", src, flags=re.M)
cells = []
for i in range(1, len(parts), 2):
    tag, body = parts[i].strip(), parts[i+1].strip("\n")
    if tag == "[markdown]":
        cells.append(nbformat.v4.new_markdown_cell("\n".join(l[2:] if l.startswith("# ") else l.lstrip("#") for l in body.splitlines())))
    else:
        cells.append(nbformat.v4.new_code_cell(body))
nb = nbformat.v4.new_notebook(cells=cells, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"}})
nbformat.write(nb, "Group4_Analysis.ipynb")
