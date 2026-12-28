import secrets

ADJECTIVES = (
    "Amber Bold Brave Bright Calm Clever Cosmic Crisp Curious Daring Eager Gentle Golden Happy "
    "Humble Jolly Keen Kind Lively Lucky Mellow Merry Nimble Patient Quick Quiet Silver Steady "
    "Sunny Swift Vivid Wise"
).split()

NOUNS = (
    "Badger Beacon Cedar Comet Condor Coral Crane Dolphin Eagle Ember Falcon Finch Fox Gazelle "
    "Harbor Heron Ibis Jaguar Kestrel Lark Lynx Maple Meteor Otter Owl Panda Puffin Raven River "
    "Sparrow Tiger Willow"
).split()


def generate_pseudonym():
    """Return a random handle such as "SwiftOtter4821", unrelated to the user's details."""
    number = secrets.randbelow(9000) + 1000
    return f"{secrets.choice(ADJECTIVES)}{secrets.choice(NOUNS)}{number}"
