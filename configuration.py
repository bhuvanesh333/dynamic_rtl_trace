"""Shared design settings and independent RTL/schematic workflow configuration."""
from dataclasses import dataclass, field
import json
import re
from pathlib import Path


DEFAULT_CONFIG = Path(__file__).resolve().parent / "data" / "input.json"


def default_yosys_executable():
    """Standalone generators use the same tool default as the application."""
    with DEFAULT_CONFIG.open(encoding="utf-8") as stream:
        return json.load(stream)["tools"]["yosys"]


def validate_top(top):
    if top is not None and (not isinstance(top, str) or
                            not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_$]*", top)):
        raise ValueError("Top must be a simple SystemVerilog module identifier")
    return top


def section(document, name, allowed):
    value = document.get(name, {})
    if not isinstance(value, dict):
        raise ValueError(f"{name} must be an object")
    unknown = value.keys() - allowed
    if unknown:
        raise ValueError(f"Unknown {name} setting(s): {', '.join(sorted(unknown))}")
    return value


@dataclass
class DesignConfig:
    workspace: Path | None = None
    output_dir: Path | None = None
    top: str | None = None


@dataclass
class ToolConfig:
    yosys: Path | None = None
    slang: Path | None = None


@dataclass
class RtlTraceConfig:
    enabled: bool = True
    rerun: bool = False
    direction: str = "backward"
    select: dict = field(default_factory=dict)
    ast_file: Path | None = None


@dataclass
class SchematicConfig:
    enabled: bool = True
    rerun: bool = False
    direction: str = "forward"
    select: dict = field(default_factory=dict)
    from_rtl: bool = False


@dataclass
class AppConfig:
    design: DesignConfig = field(default_factory=DesignConfig)
    tools: ToolConfig = field(default_factory=ToolConfig)
    rtl_trace: RtlTraceConfig = field(default_factory=RtlTraceConfig)
    schematic: SchematicConfig = field(default_factory=SchematicConfig)

    @classmethod
    def from_file(cls, path):
        with Path(path).open(encoding="utf-8") as stream:
            document = json.load(stream)
        if not isinstance(document, dict):
            raise ValueError("Config must be a JSON object")
        if "arguments" in document:
            return cls.from_test_arguments(document["arguments"])
        unknown = document.keys() - {"design", "tools", "rtl_trace", "schematic"}
        if unknown:
            raise ValueError("Use the grouped config format: design, tools, rtl_trace, schematic; see data/README.md")
        return cls(
            DesignConfig(**section(document, "design", {"workspace", "output_dir", "top"})),
            ToolConfig(**section(document, "tools", {"yosys", "slang"})),
            RtlTraceConfig(**section(document, "rtl_trace", {"enabled", "rerun", "direction", "select", "ast_file"})),
            SchematicConfig(**section(document, "schematic", {"enabled", "rerun", "direction", "select", "from_rtl"})),
        )

    @classmethod
    def from_test_arguments(cls, arguments):
        """Keep graph-harness case arguments at a single, explicit boundary."""
        if not isinstance(arguments, dict):
            raise ValueError("Test arguments must be an object")
        return cls(
            DesignConfig(arguments.get("rtl_workspace"), arguments.get("yosys_output"), arguments.get("top")),
            ToolConfig(arguments.get("yosys_executable"), arguments.get("slang_executable")),
            RtlTraceConfig(enabled=False),
            SchematicConfig(rerun=arguments.get("yosys", False), direction=arguments.get("direction", "forward"),
                            select={"module": arguments.get("module"), "signal": arguments.get("signal_name"),
                                    "bits": arguments.get("bit_range")}),
        )

    def apply_cli(self, args):
        bindings = {
            "rtl_workspace": (self.design, "workspace"), "top": (self.design, "top"),
            "output_dir": (self.design, "output_dir"), "yosys_executable": (self.tools, "yosys"),
            "slang_executable": (self.tools, "slang"), "ast": (self.rtl_trace, "enabled"),
            "rerun_ast": (self.rtl_trace, "rerun"), "ast_file": (self.rtl_trace, "ast_file"),
            "schematic": (self.schematic, "enabled"), "rerun_schematic": (self.schematic, "rerun"),
            "schematic_from_rtl": (self.schematic, "from_rtl"),
        }
        for name, (owner, field_name) in bindings.items():
            value = getattr(args, name, None)
            if value is not None:
                setattr(owner, field_name, value)
        if getattr(args, 'schematic_from_rtl', None) is True and args.schematic is None:
            self.schematic.enabled = True
        if args.direction is not None:
            self.rtl_trace.direction = self.schematic.direction = args.direction

        selection = self.rtl_trace.select
        if not isinstance(selection, dict):
            raise ValueError("rtl_trace.select must be an object")
        # RTL queries always use a complete source location. Name and bit
        # selections belong to the schematic workflow.
        for cli, key in {"module": "module",
                         "source_file": "file", "source_line": "line", "source_column": "column",
                         "source_instance": "instance", "source_scope": "scope"}.items():
            value = getattr(args, cli, None)
            if value is not None:
                selection[key] = value
        if not isinstance(self.schematic.select, dict):
            raise ValueError("schematic.select must be an object")
        for cli, key in {"module": "module", "signal_name": "signal", "bit_range": "bits"}.items():
            value = getattr(args, cli)
            if value is not None:
                self.schematic.select[key] = value
        return self

    def validate(self):
        if type(self.schematic.from_rtl) is not bool:
            raise ValueError('schematic.from_rtl must be true or false')
        for workflow in (self.rtl_trace, self.schematic):
            for name in ("enabled", "rerun"):
                if type(getattr(workflow, name)) is not bool:
                    raise ValueError(f"Workflow {name} must be true or false")
            if workflow.direction not in ("forward", "backward"):
                raise ValueError("Direction must be forward or backward")
        for owner, names in ((self.design, ("workspace", "output_dir")), (self.tools, ("yosys", "slang")),
                             (self.rtl_trace, ("ast_file",))):
            for name in names:
                value = getattr(owner, name)
                if value is not None:
                    if not isinstance(value, (str, Path)) or not str(value).strip():
                        raise ValueError(f"{name} must be a nonempty path")
                    setattr(owner, name, Path(value).resolve())
        validate_top(self.design.top)
        if self.design.output_dir is None and self.design.workspace is not None:
            self.design.output_dir = self.design.workspace.parent / "yosys_file"
        needs_workspace = self.schematic.enabled or (self.rtl_trace.enabled and self.rtl_trace.rerun)
        if needs_workspace and self.design.workspace is None:
            raise ValueError("design.workspace is required for schematic or AST generation")
        if self.rtl_trace.enabled or (self.schematic.enabled and self.schematic.from_rtl):
            self.validate_rtl()
        if self.schematic.enabled:
            self.validate_schematic()
        return self

    def validate_rtl(self):
        rtl = self.rtl_trace
        if rtl.rerun and rtl.ast_file is not None:
            raise ValueError("rtl_trace.ast_file loads an existing AST; remove it to regenerate")
        if rtl.ast_file is None and self.design.output_dir is None:
            raise ValueError("AST loading needs rtl_trace.ast_file or design.output_dir/workspace")
        select = section({"select": rtl.select}, "select", {"module", "file", "line", "column", "instance", "scope"})
        for key in ("file", "line", "column"):
            if key not in select:
                raise ValueError(f"rtl_trace.select.{key} is required when RTL tracing is enabled")
        for key in ("line", "column"):
            if type(select[key]) is not int or select[key] < 1:
                raise ValueError(f"rtl_trace.select.{key} must be a positive integer")
        for key in ("module", "file", "instance", "scope"):
            if key in select and (not isinstance(select[key], (str, Path)) or not str(select[key]).strip()):
                raise ValueError(f"rtl_trace.select.{key} must be nonempty; omit unused optional fields")

    def validate_schematic(self):
        select = section({"select": self.schematic.select}, "select", {"module", "signal", "bits"})
        for key in (() if self.schematic.from_rtl else ("module", "signal")):
            if not isinstance(select.get(key), str) or not select[key].strip():
                raise ValueError(f"schematic.select.{key} is required")
        bits = select.get("bits")
        if bits is None or str(bits).lower() == "none":
            select.pop("bits", None)
        else:
            try:
                high, low = map(int, bits.split(":")) if isinstance(bits, str) else bits
                if type(high) is not int or type(low) is not int or high < low:
                    raise ValueError()
                select["bits"] = (high, low)
            except (TypeError, ValueError):
                raise ValueError("schematic.select.bits must be HIGH:LOW") from None
