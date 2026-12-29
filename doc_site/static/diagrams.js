// The original code block stays readable until its diagram is ready.
(() => {
    const blocks = document.querySelectorAll(".documentation pre > code.language-mermaid");
    if (!blocks.length) return;

    const script = document.createElement("script");
    script.src = "https://cdn.jsdelivr.net/npm/mermaid@11.17.2/dist/mermaid.min.js";
    script.integrity = "sha384-EOXBFmc3gx5mb+vn0vPvvGqACToJD24hhacX5Yx+8NUUQrHIle/Qi5Bg9o3zKwW2";
    script.crossOrigin = "anonymous";
    script.onload = async () => {
        mermaid.initialize({
            startOnLoad: false,
            securityLevel: "strict",
            suppressErrorRendering: true,
            theme: "base",
            themeVariables: {
                darkMode: true,
                primaryColor: "#163039",
                primaryBorderColor: "#3ab7b1",
                primaryTextColor: "#e0f1fa",
                lineColor: "#aec2d8",
            },
            flowchart: {wrappingWidth: 260, rankSpacing: 40},
            htmlLabels: false,
        });

        for (const [index, code] of blocks.entries()) {
            try {
                const {svg} = await mermaid.render(`vol-diagram-${index}`, code.textContent);
                const figure = document.createElement("figure");
                figure.className = "diagram mathjax_ignore";
                figure.innerHTML = svg;
                const image = figure.querySelector("svg");
                image.setAttribute("role", "img");
                if (!image.matches("[aria-labelledby], [aria-label]")) {
                    image.setAttribute("aria-label", `Mermaid diagram ${index + 1}`);
                }

                const details = document.createElement("details");
                const summary = document.createElement("summary");
                summary.textContent = "Diagram source";
                details.append(summary);
                figure.append(details);
                const pre = code.parentElement;
                pre.replaceWith(figure);
                details.append(pre);
            } catch (error) {
                console.warn("Could not render Mermaid diagram", index + 1, error);
            }
        }
    };
    document.head.append(script);
})();
