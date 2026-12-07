import re

CONTROL = re.compile(r"[\x00-\x1f\x7f\x85  ]")
PLACEHOLDER = re.compile(r"\{([^{}]*)\}")
ALLOWED_PLACEHOLDERS = {"message", "type"}
MAX_TEMPLATE = 300
MAX_COMMAND = 1000


def validate_template(template: str) -> str:
    if CONTROL.search(template.strip()):
        raise ValueError("The command template must be a single line without control characters")
    value = template.strip()
    if not value:
        raise ValueError("The command template is empty")
    if len(value) > MAX_TEMPLATE:
        raise ValueError(f"The command template must be at most {MAX_TEMPLATE} characters")
    names = PLACEHOLDER.findall(value)
    if any(n not in ALLOWED_PLACEHOLDERS for n in names):
        raise ValueError("Only the {message} and {type} placeholders are allowed")
    if names.count("message") != 1:
        raise ValueError("The command template must contain {message} exactly once")
    rest = PLACEHOLDER.sub("", value)
    if "{" in rest or "}" in rest:
        raise ValueError("Stray braces are not allowed in the command template")
    return value


def validate_single_line(message: str) -> str:
    if CONTROL.search(message):
        raise ValueError("Messages sent through the desktop agent must be a single line")
    return message


def render_command(template: str, message: str, broadcast_type: str) -> str:
    validate_template(template)
    validate_single_line(message)
    values = {"message": message, "type": broadcast_type}
    command = PLACEHOLDER.sub(lambda m: values[m.group(1)], template.strip())
    if len(command) > MAX_COMMAND:
        raise ValueError(f"The command would be longer than {MAX_COMMAND} characters")
    return command
