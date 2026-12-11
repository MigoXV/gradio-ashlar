from gradio import components, layouts, templates

from gradio_ashlar.catalog import REFERENCES, specimen_links
from gradio_ashlar.gallery import build_gallery


def test_catalog_covers_gradio_exports(tmp_path):
    links = list(specimen_links())
    indexed = set(REFERENCES)
    for _, name, aliases, _ in links:
        for key in (name, *aliases):
            assert key not in indexed
            indexed.add(key)

    presets = {name for name, item in vars(templates).items()
               if getattr(item, "__module__", None) == templates.__name__
               and isinstance(item, type)}
    upstream = set(components.__all__) | set(layouts.__all__) | presets
    additional = {
        "AudioGallery", "ColoredCheckboxGroup", "Examples", "Blocks", "Interface",
        "ChatInterface", "TabbedInterface", "Workflow", "Info", "Success", "Warning",
        "Error", "Progress",
    }
    assert indexed == upstream | additional

    demo = build_gallery(tmp_path)
    anchors = {(block.page, getattr(block, "elem_id", None)) for block in demo.blocks.values()}
    concrete = {type(block).__name__ for block in demo.blocks.values()}
    represented_by_events_or_composition = {
        "Blocks", "Interface", "ChatInterface", "TabbedInterface", "Workflow",
        "Info", "Success", "Warning", "Error", "Progress", "Examples", "LoginButton",
    }
    for path, name, _, url in links:
        assert (path, url.partition("#")[2]) in anchors, name
        assert name in concrete | represented_by_events_or_composition
