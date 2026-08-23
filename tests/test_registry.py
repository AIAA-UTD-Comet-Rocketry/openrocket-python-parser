"""Every component class is registered, and the tree is built from direct children.

Two defects that were invisible because they never raised. A component class in a
module nothing imports is never registered, so `component_factory` quietly returns
a generic `Subcomponent` with none of that component's fields -- a nose cone with
no `shape`, a body tube with no `motormount`. And `findall('.//subcomponents/*')`
is a *recursive* search, so a stage reported every component in the rocket as its
own direct child.

Both produce a plausible object rather than an error, which is why they lasted.
"""
from xml.etree import ElementTree

import pytest

from openrocket_parser.components.components import (
    COMPONENT_REGISTRY,
    Subcomponent,
    component_factory,
)
from openrocket_parser.components.bodytube import BodyTube
from openrocket_parser.components.nosecone import NoseCone
from openrocket_parser.components.stage import Stage

# Tags this library defines a class for. Deliberately not "every tag OpenRocket
# writes": transition, launchlug, streamer, the elliptical/freeform/tube fin sets
# and the pod/booster assemblies have no class here yet, and asserting on them
# would be asserting a wish. Add to this list when you add the class.
MODELLED_TAGS = [
    "rocket",
    "stage",
    "nosecone",
    "bodytube",
    "trapezoidfinset",
    "finset",
    "innertube",
    "tubecoupler",
    "centeringring",
    "bulkhead",
    "masscomponent",
    "shockcord",
    "parachute",
    "railbutton",
    "motor",
    "motormount",
]


@pytest.mark.parametrize("tag", MODELLED_TAGS)
def test_every_modelled_component_is_registered(tag):
    """A class whose module nothing imports is a class that does not exist.

    `@register_component` runs at class-definition time. Five modules --
    bodytube, nosecone, stage, finset and motor -- were never imported, so
    fifteen tags fell through to `Subcomponent`.
    """
    assert tag in COMPONENT_REGISTRY, (
        f"<{tag}> falls back to Subcomponent; is its module imported in "
        f"openrocket_parser/components/__init__.py?"
    )


def test_an_unmodelled_tag_still_falls_back():
    """The fallback is the right behaviour for a tag we have no class for."""
    element = ElementTree.fromstring("<somethingexotic><name>X</name></somethingexotic>")
    assert isinstance(component_factory(element), Subcomponent)


NESTED = """
<stage>
    <name>Sustainer</name>
    <id>stage-1</id>
    <subcomponents>
        <nosecone>
            <name>Nose</name>
            <shape>ogive</shape>
            <length>0.3</length>
        </nosecone>
        <bodytube>
            <name>Body</name>
            <length>0.7</length>
            <radius>0.039</radius>
            <subcomponents>
                <trapezoidfinset>
                    <name>Fins</name>
                    <fincount>4</fincount>
                    <rootchord>0.15</rootchord>
                </trapezoidfinset>
            </subcomponents>
        </bodytube>
    </subcomponents>
</stage>
"""


def test_a_stage_reports_only_its_own_children():
    """Not the fin set mounted on its body tube, and not <name> and <id>.

    Both wrong answers shipped: unregistered, `Stage` fell back to
    `Subcomponent`'s recursive search and reported the fin set as its own child;
    registered, it iterated the `<stage>` element itself and reported `<name>`
    and `<id>` as components.
    """
    stage = component_factory(ElementTree.fromstring(NESTED))

    assert isinstance(stage, Stage)
    assert [c.tag for c in stage.subcomponents] == ["nosecone", "bodytube"]


def test_a_body_tube_keeps_the_children_mounted_on_it():
    """Direct-child collection must not flatten the tree, only stop recursing."""
    stage = component_factory(ElementTree.fromstring(NESTED))
    tube = stage.subcomponents[1]

    assert isinstance(tube, BodyTube)
    assert [c.tag for c in tube.subcomponents] == ["trapezoidfinset"]
    assert tube.subcomponents[0].fincount == 4


def test_a_nose_cone_reports_its_shape():
    """`NoseCone.shape` was defined, correct, and unreachable.

    Anything computing a centre of pressure needs it: a conical nose puts its CP
    at 2/3 of its length against an ogive's 0.466, and the fallback shape is
    ogive -- so a lost shape is a silently wrong answer, not an error.
    """
    stage = component_factory(ElementTree.fromstring(NESTED))
    nose = stage.subcomponents[0]

    assert isinstance(nose, NoseCone)
    assert nose.shape == "ogive"


# Only `BodyTube` looks for a `<motormount>` today. Real files also put one on an
# `<innertube>` -- the motor tube inside the airframe -- and that is a genuine gap,
# but it is a behaviour change rather than a registration fix, so it is left alone
# here and noted instead.
MOUNT = """
<bodytube>
    <name>Motor tube</name>
    <length>0.4</length>
    <motormount>
        <ignitionevent>automatic</ignitionevent>
        <overhang>0.003</overhang>
        <motor configid="cfg-1">
            <manufacturer>AeroTech</manufacturer>
            <designation>H97J</designation>
            <diameter>0.029</diameter>
            <length>0.124</length>
        </motor>
    </motormount>
</bodytube>
"""


def test_a_motor_mount_is_reachable():
    """`Motor` and `MotorMount` were modelled and unregistered, so motor data --
    which motor, from whom, how long -- could not be read out of a file at all.
    """
    tube = component_factory(ElementTree.fromstring(MOUNT))

    assert tube.motormount is not None
    motors = tube.motormount.motors
    assert [(m.manufacturer, m.designation) for m in motors] == [("AeroTech", "H97J")]
    assert tube.motormount.overhang == 0.003
