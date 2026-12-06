"""The design system: the only UI building blocks a design may use. Session 23, ADR 0031.

Why so small? A design spec is only useful if the next stage (the prototype generator, week 8) can
build every piece of it. If the model could invent a "carousel" or a "kanban board", the prototype
would have to guess what that means. A short fixed list means a spec can be checked in code
(`check_components`) and every component has a known shape: what it shows and what it offers.

The prompt gets this list from `describe()`, so the words the model reads and the words the code
checks come from the same place and can't drift apart.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class ComponentSpec:
    name: str
    description: str  # one line, shown to the model
    shows: str  # what "data it shows" means for this component
    offers: str  # what "actions it offers" means for this component


_SPECS = [
    ComponentSpec("page_header", "The title of the screen, with a back link or the main action beside it.",
                  "the screen title and, if any, a one-line subtitle", "back, or the one main action of the page"),
    ComponentSpec("list", "Rows of the same kind of thing, one row each.",
                  "the fields shown in each row", "open a row, act on a row (edit, remove), add a row"),
    ComponentSpec("card", "One thing shown as a block, with a few facts about it.",
                  "the facts on the card", "open it, or a button on the card"),
    ComponentSpec("form", "A group of fields that is saved or sent together.",
                  "what is pre-filled, if anything", "submit, cancel"),
    ComponentSpec("field", "One input inside a form: text, number, date, choice or toggle.",
                  "its label, its current value and its rule (required, a format)", "type, pick or toggle"),
    ComponentSpec("button", "One action that is not part of a form.",
                  "its label", "click"),
    ComponentSpec("banner", "A message bar on the screen: a warning, an error or a success note.",
                  "the message", "dismiss, or one link in the message"),
    ComponentSpec("modal", "A small window over the screen that asks for one decision.",
                  "the question and what is at stake", "confirm, cancel"),
    ComponentSpec("tabs", "Switches between a few views on the same screen.",
                  "the name of each view", "pick a view"),
    ComponentSpec("empty_state", "What the screen shows when there is nothing to show yet.",
                  "a sentence saying why it's empty", "the one action that fills it"),
]

COMPONENTS: dict[str, ComponentSpec] = {c.name: c for c in _SPECS}

# Every screen has these four states, even if one is plain (an "empty" form is an untouched form).
# A story can add more ("offline", "partially saved"). The names are lower case so code can compare them.
STANDARD_STATES = ("empty", "loading", "error", "success")


def describe() -> str:
    """The design system as text for the model's brief. One line per component."""
    lines = []
    for c in COMPONENTS.values():
        lines.append(f"- {c.name}: {c.description} Shows: {c.shows}. Offers: {c.offers}.")
    return "\n".join(lines)


# The channels a message template may use (Session 23, ADR 0032). Messages are designed items next to the
# screens: a banner on a screen is a screen component, not a message. A message reaches a person outside the product.
CHANNELS: dict[str, str] = {
    "sms": "A text message. Plain text, about 160 characters, no formatting.",
    "push": "A phone notification: a short title and a body of one or two lines.",
    "email": "An email: a subject line and a short body.",
}


def describe_channels() -> str:
    return "\n".join(f"- {name}: {text}" for name, text in CHANNELS.items())
