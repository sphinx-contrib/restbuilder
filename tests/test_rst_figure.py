from shutil import copyfile

import pytest
from docutils import nodes

from tests.utils import build_singlerst, build_sphinx, parse_doc


@pytest.mark.parametrize("build", [build_sphinx, build_singlerst])
def test_figure_round_trip(tmp_path, build):
    source = tmp_path / "source"
    output = tmp_path / "output"
    source.mkdir()
    (source / "dot.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="1" height="1"/>'
    )
    (source / "index.rst").write_text(
        "Title\n=====\n\n.. image:: dot.svg\n\n"
        ".. figure:: dot.svg\n"
        "   :alt: A dot\n   :width: 8px\n   :target: https://example.org/\n"
        "   :align: center\n   :figwidth: 50%\n   :figclass: framed\n\n"
        "   The *caption*.\n\n   A legend.\n\nAfterwards.\n"
        "\n.. figure:: dot.svg\n\n   ..\n\n   Legend without a caption.\n"
    )
    build(str(source), str(output))
    copyfile(source / "dot.svg", output / "dot.svg")
    document = parse_doc(str(output), "index")
    assert not list(document.traverse(nodes.system_message))
    section = next(iter(document.traverse(nodes.section)))
    _, image, figure, following, uncaptioned = section.children
    assert isinstance(image, nodes.image) and image["uri"] == "dot.svg"
    assert isinstance(figure, nodes.figure)
    assert (figure["align"], figure["width"], figure["classes"]) == (
        "center", "50%", ["framed"]
    )
    reference, caption, legend = figure.children
    assert reference["refuri"] == "https://example.org/"
    assert (reference[0]["uri"], reference[0]["alt"], reference[0]["width"]) == (
        "dot.svg", "A dot", "8px"
    )
    assert isinstance(caption, nodes.caption) and isinstance(caption[1], nodes.emphasis)
    assert isinstance(legend, nodes.legend) and legend.astext() == "A legend."
    assert caption.astext() == "The caption."
    assert following.astext() == "Afterwards."
    assert isinstance(uncaptioned, nodes.figure)
    assert [type(child) for child in uncaptioned] == [nodes.image, nodes.legend]
    assert uncaptioned[1].astext() == "Legend without a caption."
