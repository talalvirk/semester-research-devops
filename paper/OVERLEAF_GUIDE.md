# How to finish the paper in Overleaf (do this last)

## 1. Create the project
1. Sign in at overleaf.com → **Templates** → search "Science-family journals".
2. Open "A simple LaTeX template for the Science-family journals" (it covers Science and Science Advances) → **Open as Template**.
3. Keep the template's `scicite.sty` and `sciencemag.bst`. Delete its example `.tex` and `.bib` files.

## 2. Upload your files
- Upload `manuscript.tex` and `references.bib`.
- Create a folder `figures/` and upload every `.pdf` from `paper/figures/`, including `architecture.pdf`.
- Menu (top left) → **Main document** = `manuscript.tex`.
- Click **Recompile**. If citations show `[?]`, recompile once more.

## 3. LaTeX basics you need
| Want | Write |
|---|---|
| New paragraph | blank line |
| Heading | `\section*{...}`, `\subsection*{...}` |
| Bold / italic | `\textbf{...}` / `\emph{...}` |
| Citation | `\cite{key}` (keys in references.bib) |
| Percent / underscore | `\%` / `\_` (a bare `%` starts a comment) |
| Code or file name | `\texttt{compose.yaml}` |

## 4. Add the architecture figure
Paste this before `\clearpage` in the "Figures and Tables" part, and mention it in the text as "Fig.~7":
```latex
\begin{figure}[!ht]
\centering
\includegraphics[width=\textwidth]{figures/architecture.pdf}
\caption{\textbf{System architecture.} Angular frontend, PHP REST API and internal Python ML service on a private Docker bridge network.}
\end{figure}
```

## 5. Final checks and export
- Ctrl+F for `[`: no placeholders should remain.
- **Download PDF** → save as `Journal_Manuscript.pdf`.
- Menu → **Download Source** (zip).
- Put both in the repo's `paper/` folder → commit → push.
