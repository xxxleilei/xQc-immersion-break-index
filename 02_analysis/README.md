# Analysis notebooks

The existing notebooks document early exploration. They are not the canonical
pipeline while they still duplicate code.

Empty placeholder notebooks were removed after their reusable logic moved into
`03_src/`.

Run the reproducible analysis from the project root:

```powershell
python 03_src/run_pipeline.py
```

Move reusable logic into `03_src/` before updating a notebook, so the notebook
and command-line results cannot silently diverge.
