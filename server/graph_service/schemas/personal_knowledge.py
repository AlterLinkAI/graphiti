"""
Personal Knowledge Schema for extracting facts from conversations.

Entity types: SELF, PERSON, PLACE, OBJECT, PROJECT, EVENT, SKILL, STATE
Edge types: Relationships, Ownership, Work, Location, Event, State, Financial
"""

from pydantic import BaseModel


# =============================================================================
# Entity Types
# =============================================================================

class Self(BaseModel):
    """The owner of the account/conversation. The main person whose facts are being collected.
    Use this type for the assistant or bot that represents the tenant."""
    pass


class Person(BaseModel):
    """An individual human being mentioned in the conversation.
    Includes family members (spouse, parents, children), friends, colleagues, acquaintances.
    Extract full names when available, use nicknames if that's how they're referred to."""
    pass


class Place(BaseModel):
    """A physical location or geographical entity.
    Includes cities, countries, addresses, offices, apartments, cafes, restaurants.
    Can be general (Kyiv) or specific (office on Main Street)."""
    pass


class Object(BaseModel):
    """A physical or digital thing/item that can be owned or used.
    Includes devices (phone, laptop, car), equipment, furniture, documents.
    Extract specific names when mentioned (MacBook Pro, iPhone 15)."""
    pass


class Project(BaseModel):
    """A work project, business venture, or ongoing initiative.
    Includes company projects, side businesses, open source projects, creative works.
    Can be professional or personal projects."""
    pass


class Event(BaseModel):
    """A significant occurrence, meeting, appointment, or happening.
    Includes conferences, birthdays, meetings, trips, deadlines.
    Events have temporal context (past, present, or future)."""
    pass


class Skill(BaseModel):
    """A professional or personal ability, competence, or knowledge area.
    Includes programming languages, frameworks, soft skills, languages spoken.
    Can be technical (Python, Docker) or non-technical (management, English)."""
    pass


class State(BaseModel):
    """A current condition, status, or ongoing situation of a person.
    Includes health status (sick, healthy), emotional state, life situation.
    States are temporary and can change over time."""
    pass


# =============================================================================
# Edge Types (Relationships)
# =============================================================================

class Spouse(BaseModel):
    """Marital relationship between two people. Wife, husband, partner."""
    pass


class Parent(BaseModel):
    """Parent-child relationship. Mother, father of someone."""
    pass


class Child(BaseModel):
    """Child-parent relationship. Son, daughter of someone."""
    pass


class Friend(BaseModel):
    """Friendship relationship between two people. Close friend, buddy."""
    pass


class Colleague(BaseModel):
    """Work relationship between two people. Coworker, team member."""
    pass


class ReportsTo(BaseModel):
    """Reporting relationship in work context. Manager, boss, supervisor."""
    pass


class Knows(BaseModel):
    """General acquaintance relationship. Knows someone, met someone."""
    pass


class Owns(BaseModel):
    """Ownership relationship. Owns a car, has a phone, possesses something."""
    pass


class OwnedBefore(BaseModel):
    """Past ownership. Previously owned, used to have."""
    pass


class Wants(BaseModel):
    """Desire to own or acquire something. Wants to buy, wishes to have."""
    pass


class WorksOn(BaseModel):
    """Working on a project or task. Developing, building, creating."""
    pass


class WorksAt(BaseModel):
    """Employment relationship with a company or organization."""
    pass


class HasSkill(BaseModel):
    """Person has a particular skill or competence."""
    pass


class Learning(BaseModel):
    """Currently learning or studying something."""
    pass


class Uses(BaseModel):
    """Uses a tool, technology, or resource regularly."""
    pass


class LivesIn(BaseModel):
    """Residential relationship with a place. Lives in a city, apartment."""
    pass


class TripsTo(BaseModel):
    """Travel relationship. Travels to, visits a place."""
    pass


class LocatedAt(BaseModel):
    """Something is located at a place. Office is in a building."""
    pass


class ScheduledFor(BaseModel):
    """Event is scheduled for a time or place."""
    pass


class Attended(BaseModel):
    """Attended an event or meeting."""
    pass


class WithPerson(BaseModel):
    """Event or activity involves a person. Meeting with, trip with."""
    pass


class AtLocation(BaseModel):
    """Event happens at a location."""
    pass


class HasState(BaseModel):
    """Person has a state or condition. Is sick, is busy."""
    pass


class HasHabit(BaseModel):
    """Person has a recurring habit or routine."""
    pass


class HasHobby(BaseModel):
    """Person has a hobby or interest."""
    pass


class HasRate(BaseModel):
    """Financial rate. Hourly rate, salary."""
    pass


class HasAccount(BaseModel):
    """Has an account somewhere. Bank account, social media account."""
    pass


# =============================================================================
# Schema Registration
# =============================================================================

PERSONAL_KNOWLEDGE_ENTITY_TYPES: dict[str, type[BaseModel]] = {
    'Self': Self,
    'Person': Person,
    'Place': Place,
    'Object': Object,
    'Project': Project,
    'Event': Event,
    'Skill': Skill,
    'State': State,
}

PERSONAL_KNOWLEDGE_EDGE_TYPES: dict[str, type[BaseModel]] = {
    'SPOUSE': Spouse,
    'PARENT': Parent,
    'CHILD': Child,
    'FRIEND': Friend,
    'COLLEAGUE': Colleague,
    'REPORTS_TO': ReportsTo,
    'KNOWS': Knows,
    'OWNS': Owns,
    'OWNED_BEFORE': OwnedBefore,
    'WANTS': Wants,
    'WORKS_ON': WorksOn,
    'WORKS_AT': WorksAt,
    'HAS_SKILL': HasSkill,
    'LEARNING': Learning,
    'USES': Uses,
    'LIVES_IN': LivesIn,
    'TRIPS_TO': TripsTo,
    'LOCATED_AT': LocatedAt,
    'SCHEDULED_FOR': ScheduledFor,
    'ATTENDED': Attended,
    'WITH_PERSON': WithPerson,
    'AT_LOCATION': AtLocation,
    'HAS_STATE': HasState,
    'HAS_HABIT': HasHabit,
    'HAS_HOBBY': HasHobby,
    'HAS_RATE': HasRate,
    'HAS_ACCOUNT': HasAccount,
}

# Maps (source_entity_type, target_entity_type) to allowed edge types
PERSONAL_KNOWLEDGE_EDGE_TYPE_MAP: dict[tuple[str, str], list[str]] = {
    # Person-Person relationships
    ('Self', 'Person'): ['SPOUSE', 'PARENT', 'CHILD', 'FRIEND', 'COLLEAGUE', 'REPORTS_TO', 'KNOWS'],
    ('Person', 'Self'): ['SPOUSE', 'PARENT', 'CHILD', 'FRIEND', 'COLLEAGUE', 'REPORTS_TO', 'KNOWS'],
    ('Person', 'Person'): ['SPOUSE', 'PARENT', 'CHILD', 'FRIEND', 'COLLEAGUE', 'REPORTS_TO', 'KNOWS'],

    # Ownership relationships
    ('Self', 'Object'): ['OWNS', 'OWNED_BEFORE', 'WANTS', 'USES'],
    ('Person', 'Object'): ['OWNS', 'OWNED_BEFORE', 'WANTS', 'USES'],

    # Work relationships
    ('Self', 'Project'): ['WORKS_ON'],
    ('Person', 'Project'): ['WORKS_ON'],
    ('Self', 'Skill'): ['HAS_SKILL', 'LEARNING'],
    ('Person', 'Skill'): ['HAS_SKILL', 'LEARNING'],

    # Location relationships
    ('Self', 'Place'): ['LIVES_IN', 'TRIPS_TO', 'LOCATED_AT', 'WORKS_AT'],
    ('Person', 'Place'): ['LIVES_IN', 'TRIPS_TO', 'LOCATED_AT', 'WORKS_AT'],
    ('Object', 'Place'): ['LOCATED_AT'],
    ('Project', 'Place'): ['LOCATED_AT'],

    # Event relationships
    ('Self', 'Event'): ['SCHEDULED_FOR', 'ATTENDED'],
    ('Person', 'Event'): ['SCHEDULED_FOR', 'ATTENDED'],
    ('Event', 'Person'): ['WITH_PERSON'],
    ('Event', 'Place'): ['AT_LOCATION'],

    # State relationships
    ('Self', 'State'): ['HAS_STATE', 'HAS_HABIT', 'HAS_HOBBY'],
    ('Person', 'State'): ['HAS_STATE', 'HAS_HABIT', 'HAS_HOBBY'],
}
