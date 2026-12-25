import secrets

ADJECTIVES = [
    "Ancient", "Awkward", "Cosmic", "Cranky", "Cursed", "Dizzy", "Dramatic",
    "Feral", "Forbidden", "Grumpy", "Haunted", "Hollow", "Invisible", "Moldy",
    "Mysterious", "Restless", "Sleepy", "Sneaky", "Soggy", "Spooky", "Unhinged",
    "Wobbly",
]
NOUNS = [
    "Banana", "Broomstick", "Cactus", "Cauldron", "Cabbage", "Ghost", "Goblin",
    "Lantern", "Muffin", "Mummy", "Noodle", "Octopus", "Pickle", "Pigeon",
    "Potato", "Pumpkin", "Raccoon", "Skeleton", "Toaster", "Turnip", "Waffle",
    "Wizard",
]

# No 0/o or 1/i/l, which are easy to mix up when reading a code out
CODE_ALPHABET = "abcdefghjkmnpqrstuvwxyz23456789"


def random_room_name():
    return f"{secrets.choice(ADJECTIVES)} {secrets.choice(NOUNS)}"


def random_room_code():
    code = "".join(secrets.choice(CODE_ALPHABET) for _ in range(8))
    return f"{code[:4]}-{code[4:]}"
