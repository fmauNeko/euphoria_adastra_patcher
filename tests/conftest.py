from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest


def _write_crlf(path: Path, lines: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(("\r\n".join(lines) + "\r\n").encode("utf-8"))


@pytest.fixture
def fixture_pack(tmp_path: Path) -> Callable[[], Path]:
    def build() -> Path:
        pack_root = tmp_path / "Fixture Pack + Spaces"
        shaders_root = pack_root / "shaders"

        _write_crlf(
            shaders_root / "dimension.properties",
            [
                "#if MC_VERSION > 10710",
                "",
                "# Overworld - All unknown dimensions are considered as Overworld because of the * wildcard",
                "dimension.world0=*",
                "",
                "# Nether",
                "dimension.world-1=minecraft:the_nether minecraft:nether \\",
                "\\",
                "ad_astra:venus ad_astra:mercury \\",
                "\\",
                "the_bumblezone:the_bumblezone",
                "",
                "# End",
                "dimension.world1=minecraft:the_end minecraft:end \\",
                "\\",
                "ad_astra:moon ad_astra:earth_orbit \\",
                "\\",
                "minecraft:thermalpoint",
                "",
                "#else",
                "",
                "dimension.world0=*",
                "dimension.world-1=Nether",
                'dimension.world1="The End"',
                "",
                "#endif",
            ],
        )
        _write_crlf(
            shaders_root / "world0" / "composite.fsh",
            [
                "#version 130",
                "",
                "#define FRAGMENT_SHADER",
                "#define OVERWORLD",
                "#define COMPOSITE",
                "",
                '#include "/program/composite.glsl"',
            ],
        )
        _write_crlf(
            shaders_root / "world0" / "composite.vsh",
            [
                "#version 130",
                "",
                "#define VERTEX_SHADER",
                "#define OVERWORLD",
                "#define COMPOSITE",
                "",
                '#include "/program/composite.glsl"',
            ],
        )
        _write_crlf(
            shaders_root / "world0" / "gbuffers_block.fsh",
            [
                "#version 130",
                "",
                "#define FRAGMENT_SHADER",
                "#define OVERWORLD",
                "#define GBUFFERS_BLOCK",
                "",
                '#include "/program/gbuffers_block.glsl"',
            ],
        )
        _write_crlf(
            shaders_root / "lib" / "fixture.glsl",
            [
                "#version 130",
                "",
                "#ifdef OVERWORLD",
                "const int fixture_dimension = 0;",
                "#endif",
            ],
        )

        return pack_root

    return build
