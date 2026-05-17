import configparser
import io
import os
from dataclasses import dataclass, field

_TRIGGERS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'triggers')


def _load_descriptions(filename: str, section: str) -> dict[int, str]:
    path = os.path.join(_TRIGGERS_DIR, filename)
    if not os.path.exists(path):
        return {}
    c = configparser.ConfigParser(interpolation=None)
    c.optionxform = str
    c.read(path, encoding='utf-8')
    result: dict[int, str] = {}
    if section in c:
        for key, value in c[section].items():
            try:
                result[int(key)] = value.strip()
            except ValueError:
                pass
    return result


_event_descriptions: dict[int, str] | None = None
_action_descriptions: dict[int, str] | None = None


def get_event_desc(evt_type: int) -> str:
    global _event_descriptions
    if _event_descriptions is None:
        _event_descriptions = _load_descriptions('events.ini', 'YREvents')
    return _event_descriptions.get(evt_type, '')


def get_action_desc(act_type: int) -> str:
    global _action_descriptions
    if _action_descriptions is None:
        _action_descriptions = _load_descriptions('actions.ini', 'YRActions')
    return _action_descriptions.get(act_type, '')


@dataclass
class Event:
    id: str
    event_type: int
    params: list[str] = field(default_factory=list)


@dataclass
class Action:
    id: str
    action_type: int
    params: list[str] = field(default_factory=list)


@dataclass
class Trigger:
    id: str
    name: str
    house: str
    linked_id: str
    disabled: bool = False
    easy: str = "0"
    normal: str = "0"
    hard: str = "0"
    persistence: str = "0"
    events: list[Event] = field(default_factory=list)
    actions: list[Action] = field(default_factory=list)


@dataclass
class Tag:
    id: str
    persistence: int
    name: str
    trigger_id: str


class MapParser:
    COLOR_MAP = {
        'DarkBlue':     '#4444CC',
        'DarkSky':      '#4488CC',
        'Orange':       '#DD8800',
        'LightGrey':    '#CCCCCC',
        'Grey':         '#888888',
        'DarkRed':      '#CC4444',
        'Purple':       '#AA44FF',
        'SteelBlue':    '#6688AA',
        'Green':        '#44AA44',
        'DarkGreen':    '#228B22',
        'Red':          '#EE4444',
        'Blue':         '#4444FF',
        'Yellow':       '#DDDD00',
        'Pink':         '#EE88AA',
        'Teal':         '#44AAAA',
        'Brown':        '#886644',
        'White':        '#EEEEEE',
    }

    def __init__(self):
        self.triggers: dict[str, Trigger] = {}
        self.events: dict[str, list[Event]] = {}
        self.actions: dict[str, list[Action]] = {}
        self.tags: dict[str, Tag] = {}
        self.house_colors: dict[str, str] = {}
        self.filepath: str = ""

    def parse(self, filepath: str):
        self.filepath = filepath
        content, _ = self._read_file(filepath)

        # Preprocess: fix lines that break configparser
        lines = content.split('\n')
        cleaned = []
        for line in lines:
            stripped = line.strip()
            if stripped == '=':
                continue
            # Content-Type lines
            if stripped.lower().startswith('content-type:') or stripped.lower().startswith('charset='):
                continue
            cleaned.append(line)
        content = '\n'.join(cleaned)

        config = configparser.ConfigParser()
        config.optionxform = str
        config.read_file(io.StringIO(content))

        self._parse_events(config)
        self._parse_actions(config)
        self._parse_triggers(config)
        self._parse_tags(config)
        self._parse_house_colors(config)
        self._link_by_id()

    def _read_file(self, filepath: str) -> tuple[str, str]:
        with open(filepath, 'rb') as f:
            raw = f.read()

        # Try strict decoding
        for enc in ['utf-8', 'gbk', 'gb18030']:
            try:
                return raw.decode(enc), enc
            except UnicodeDecodeError:
                continue

        # Chinese encoding with error replacement (handles binary junk in file)
        try:
            content = raw.decode('gbk', errors='replace')
            # Only use if the important sections look OK
            if '[Triggers]' in content or '[Events]' in content:
                return content, 'gbk'
        except Exception:
            pass

        # Try gb18030 with replacement
        try:
            content = raw.decode('gb18030', errors='replace')
            if '[Triggers]' in content or '[Events]' in content:
                return content, 'gb18030'
        except Exception:
            pass

        # Fallback to latin-1 (always works)
        return raw.decode('latin-1'), 'latin-1'

    def _parse_events(self, config: configparser.ConfigParser):
        if 'Events' not in config:
            return
        for evt_id, value in config['Events'].items():
            # Format: Count,Type,Params...[,Type,Params...]
            # e.g.: 1,13,0,5  or  2,13,0,0,54,0,0
            parts = [p.strip() for p in value.split(',')]
            if not parts:
                continue
            try:
                count = int(parts[0])
            except ValueError:
                continue
            idx = 1
            for _ in range(count):
                if idx >= len(parts):
                    break
                try:
                    evt_type = int(parts[idx])
                except ValueError:
                    evt_type = -1
                idx += 1
                param_end = self._find_event_param_end(evt_type)
                params = parts[idx:idx + param_end] if param_end > 0 else []
                idx += param_end
                evt = Event(id=evt_id, event_type=evt_type, params=params)
                self.events.setdefault(evt_id, []).append(evt)

    def _find_event_param_end(self, evt_type: int) -> int:
        # Known event param counts (type -> number of params)
        # Most events have fixed param counts; we just take everything up to next number
        # that looks like a type (or end of list)
        return 4  # conservative default

    def _parse_actions(self, config: configparser.ConfigParser):
        if 'Actions' not in config:
            return
        for act_id, value in config['Actions'].items():
            # Format: NUM,A1,A1P1..A1P7,A2,A2P1..A2P7,...
            # Each action: 1 type + 7 params = 8 fields
            parts = [p.strip() for p in value.split(',')]
            if not parts:
                continue
            try:
                count = int(parts[0])
            except ValueError:
                continue
            idx = 1
            for _ in range(count):
                if idx >= len(parts):
                    break
                try:
                    act_type = int(parts[idx])
                except ValueError:
                    idx += 8
                    continue
                params = parts[idx + 1:idx + 8] if idx + 8 <= len(parts) else parts[idx + 1:]
                self.actions.setdefault(act_id, []).append(
                    Action(id=act_id, action_type=act_type, params=params)
                )
                idx += 8

    def _parse_triggers(self, config: configparser.ConfigParser):
        if 'Triggers' not in config:
            return
        for trig_id, value in config['Triggers'].items():
            parts = [p.strip() for p in value.split(',')]
            if len(parts) < 8:
                continue

            house = parts[0]
            linked_id = parts[1]
            name = parts[2]
            disabled = parts[3] == '1'
            easy = parts[4]
            normal = parts[5]
            hard = parts[6]
            persistence = parts[7]

            trigger = Trigger(
                id=trig_id,
                name=name,
                house=house,
                linked_id=linked_id,
                disabled=disabled,
                easy=easy,
                normal=normal,
                hard=hard,
                persistence=persistence,
            )
            self.triggers[trig_id] = trigger

    def _link_by_id(self):
        for trig_id, trigger in self.triggers.items():
            if trig_id in self.events:
                trigger.events = self.events[trig_id]
            if trig_id in self.actions:
                trigger.actions = self.actions[trig_id]

    def _parse_house_colors(self, config: configparser.ConfigParser):
        sections = config.sections()
        for section in sections:
            if not config.has_option(section, 'Color'):
                continue
            color_name = config[section].get('Color', '').strip()
            if not color_name:
                continue
            # Register both exact section name and without " House" suffix
            self.house_colors[section] = color_name
            if section.endswith(' House'):
                base = section[:-6]
                if base not in self.house_colors:
                    self.house_colors[base] = color_name
            else:
                with_house = section + ' House'
                if with_house not in self.house_colors:
                    self.house_colors[with_house] = color_name

    def get_house_hex(self, house: str) -> str | None:
        color_name = self.house_colors.get(house)
        if color_name:
            return self.COLOR_MAP.get(color_name)
        # strip ' House' suffix and retry
        if house.endswith(' House'):
            color_name = self.house_colors.get(house[:-6])
            if color_name:
                return self.COLOR_MAP.get(color_name)
        return None

    def _parse_tags(self, config: configparser.ConfigParser):
        if 'Tags' not in config:
            return
        for tag_id, value in config['Tags'].items():
            # Format: ID=PERSISTENCE,NAME,TRIGGER_ID
            parts = [p.strip() for p in value.split(',')]
            if len(parts) >= 3:
                try:
                    persistence = int(parts[0])
                except ValueError:
                    persistence = 0
                self.tags[tag_id] = Tag(
                    id=tag_id,
                    persistence=persistence,
                    name=parts[1],
                    trigger_id=parts[2],
                )

    def get_tag_persistence(self, trigger_id: str) -> int | None:
        for tag in self.tags.values():
            if tag.trigger_id == trigger_id:
                return tag.persistence
        return None
