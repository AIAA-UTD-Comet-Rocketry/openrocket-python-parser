"""Component package.

Importing this package registers every component class with
`components.COMPONENT_REGISTRY`.

**These imports are not unused.** `@register_component` runs at class-definition
time, so a component class in a module nothing imports is never registered, and
`component_factory` silently falls back to the generic `Subcomponent` -- which
has none of that component's fields. Before this file had them, 15 of the 26
tags OpenRocket writes fell through: a nose cone had no `shape`, a body tube had
no `motormount`, and every fin set but the trapezoidal one had no chords.
"""

from openrocket_parser.components import bodytube as bodytube
from openrocket_parser.components import finset as finset
from openrocket_parser.components import motor as motor
from openrocket_parser.components import nosecone as nosecone
from openrocket_parser.components import rocket as rocket
from openrocket_parser.components import stage as stage
