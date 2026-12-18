# Design direction — Clear Workspace / Liquid Glass

## Principes

1. **Glass is a functional layer.** Use it on the navigation shell, the floating top bar and transient controls. Keep tables, data cards, forms and dense operational content opaque and readable.
2. **Quiet hierarchy.** Neutral light canvas, restrained system typography, fewer borders, consistent spacing and blue as a focused action color.
3. **Real optical cues.** The top bar overlays scrollable application content; a sanitized, inert clone is aligned under the glass surface and filtered with SVG `feDisplacementMap`. The map encodes edge normals and a restrained specular mask. Three color channels are displaced separately and recombined to produce subtle chromatic separation.
4. **Pointer response is secondary.** The specular highlight follows pointer position gently. No continuous decorative motion; reduced motion and reduced transparency are respected.
5. **Operational focus.** The first screen prioritizes item-code lookup, stock counts, item custody, review/inspection queues and recent item movements. The item code remains the starting point, not the plate number.

## Apple references consulted

- Apple Human Interface Guidelines — Materials: <https://developer.apple.com/design/human-interface-guidelines/materials>
- Apple — Introducing Liquid Glass: <https://developer.apple.com/documentation/technologyoverviews/liquid-glass>
- Apple — Applying Liquid Glass to custom views: <https://developer.apple.com/documentation/swiftui/applying-liquid-glass-to-custom-views>

## Open-source research (licenses checked)

- `samasante/liquid-glass` — MIT, https://github.com/samasante/liquid-glass. Studied the SDF displacement map, multi-pass RGB refraction, specular mask, live DOM copy mode and browser caveats.
- `tomagranate/liquid-glass` — MIT, https://github.com/tomagranate/liquid-glass. Studied its framework-independent SVG engine, React hook and optional WebGL backend.
- `PallavAg/liquid-glass-web-react` — MIT, https://github.com/PallavAg/liquid-glass-web-react. Compared the React integration and SVG filter pipeline.
- `Simonstorms/lore-glass` — MIT, https://github.com/Simonstorms/lore-glass. Reviewed interaction patterns and component hierarchy.

No source code from these repositories is bundled into Clichê Control. The project keeps its own optical component and adds no runtime package dependency.

## Scope / non-goals

- This is a web rendering approximation, not Apple's private native compositor. Browser SVG filters and DOM cloning have different rendering and performance characteristics.
- No backend route, database model, migration, production spreadsheet or data file is changed.
- Existing routes, authentication, role access, item drawer, forms and operational modules remain in the application shell.


## Nota de implementação 2.2.3

A folha `frontend-react/src/styles/liquid-minimal.css` precisa ser importada no ponto de entrada `frontend-react/src/main.tsx`, depois dos estilos base, motion, experiência, direção visual e óptica. Sem esse import, o arquivo permanece no repositório, mas não é incluído pelo Vite no bundle: os seletores `cld-*` do dashboard não recebem layout grid, as substituições claras do shell não são aplicadas e o conteúdo pode ficar sob a barra superior.
