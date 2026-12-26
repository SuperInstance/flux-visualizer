"""Tests for the FLUX visualizer - control flow graph rendering."""
import importlib.util
import os

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load(module_name, filename):
    """Load a sibling module by path so the test works under any import mode."""
    path = os.path.join(REPO_ROOT, filename)
    spec = importlib.util.spec_from_file_location(module_name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


visualizer = _load("flux_visualizer", "visualizer.py")

HALT = 0x00
MOVI = 0x18
CMP_EQ = 0x2C
JZ = 0x3C
JNZ = 0x3D

BRANCH_PROGRAM = [MOVI, 0, 10, CMP_EQ, 1, 0, 0, JZ, 1, 5, 0, HALT, MOVI, 2, 99, HALT]
LOOP_PROGRAM = [MOVI, 0, 5, 0x09, 0, JNZ, 0, 0xFC, 0, HALT]


class TestConfig:
    def test_simple_program_is_a_single_entry_block(self):
        cfg = visualizer.FluxVisualizer().build_cfg([MOVI, 0, 42, HALT])
        assert len(cfg.nodes) == 1
        assert cfg.nodes[0].node_type == visualizer.NodeType.ENTRY
        assert cfg.entry_node == 0

    def test_block_instructions_are_listed_with_their_pc(self):
        cfg = visualizer.FluxVisualizer().build_cfg([MOVI, 0, 42, HALT])
        instructions = cfg.nodes[0].instructions
        assert "MOVI" in instructions[0]
        assert "HALT" in instructions[1]

    def test_branch_program_splits_into_blocks(self):
        cfg = visualizer.FluxVisualizer().build_cfg(BRANCH_PROGRAM)
        assert len(cfg.nodes) == 3
        types = {node.node_type for node in cfg.nodes}
        assert visualizer.NodeType.ENTRY in types
        assert visualizer.NodeType.HALT in types

    def test_branch_has_a_taken_and_a_fall_edge(self):
        cfg = visualizer.FluxVisualizer().build_cfg(BRANCH_PROGRAM)
        labels = {label for _, _, label in cfg.edges}
        assert "taken" in labels
        assert "fall" in labels

    def test_branch_node_lists_its_successors(self):
        cfg = visualizer.FluxVisualizer().build_cfg(BRANCH_PROGRAM)
        entry = cfg.nodes[0]
        assert len(entry.successors) == 2

    def test_halt_node_has_no_successors(self):
        cfg = visualizer.FluxVisualizer().build_cfg(BRANCH_PROGRAM)
        halt = [n for n in cfg.nodes if n.node_type == visualizer.NodeType.HALT]
        assert halt
        assert all(node.successors == [] for node in halt)

    def test_loop_produces_a_back_edge(self):
        cfg = visualizer.FluxVisualizer().build_cfg(LOOP_PROGRAM)
        assert any(src >= dst for src, dst, _ in cfg.edges)

    def test_empty_program_produces_an_empty_graph(self):
        cfg = visualizer.FluxVisualizer().build_cfg([])
        assert cfg.nodes == []
        assert cfg.edges == []


class TestSvg:
    def test_svg_is_well_formed(self):
        cfg = visualizer.FluxVisualizer().build_cfg([MOVI, 0, 42, HALT])
        svg = cfg.to_svg()
        assert svg.startswith("<svg")
        assert "</svg>" in svg

    def test_svg_contains_one_rect_per_node(self):
        cfg = visualizer.FluxVisualizer().build_cfg(BRANCH_PROGRAM)
        svg = cfg.to_svg()
        assert svg.count("<rect") == len(cfg.nodes)

    def test_svg_labels_the_blocks(self):
        cfg = visualizer.FluxVisualizer().build_cfg([MOVI, 0, 42, HALT])
        svg = cfg.to_svg()
        assert "BB0" in svg
        assert "PC 0" in svg

    def test_svg_size_is_configurable(self):
        cfg = visualizer.FluxVisualizer().build_cfg([MOVI, 0, 42, HALT])
        svg = cfg.to_svg(width=640, height=480)
        assert 'width="640"' in svg
        assert 'height="480"' in svg

    def test_svg_of_an_empty_graph_does_not_fail(self):
        cfg = visualizer.FluxVisualizer().build_cfg([])
        svg = cfg.to_svg()
        assert "</svg>" in svg


class TestHtml:
    def test_html_embeds_the_graph(self):
        cfg = visualizer.FluxVisualizer().build_cfg([MOVI, 0, 42, HALT])
        html = cfg.to_html()
        assert "<html>" in html
        assert "<svg" in html
        assert "FLUX" in html

    def test_html_closes_the_document(self):
        cfg = visualizer.FluxVisualizer().build_cfg([MOVI, 0, 42, HALT])
        assert cfg.to_html().rstrip().endswith("</html>")
