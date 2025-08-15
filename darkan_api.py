import time
from datetime import datetime, timedelta
from pymongo import MongoClient
import requests

client = MongoClient('mongodb://localhost:27017/')
db = client['darkanpixels']

def getMetadataCollection():
    return db['site-metadata']

def getPlayerCollection():
    return db['players']

def getSkillHubCollection():
    return db['skill-hub']

def _getCurrentDate() -> str:
    now = datetime.now()
    current_day, current_month, current_year = now.day, now.month, now.year
    return f"{current_day}-{current_month}-{current_year}"

def _getDaysBackDate(daysBack: int) -> str:
    now = datetime.now()
    past_date = now - timedelta(days=daysBack)
    past_day, past_month, past_year = past_date.day, past_date.month, past_date.year
    return f"{past_day}-{past_month}-{past_year}"

def getPlayerCount() -> str:
    return str(requests.get(f'https://api.darkan.org/v1/world/online').json()["count"])

def getPlayerFile(displayName: str) -> str:
    return requests.get(f'https://api.darkan.org/v1/players/remake/{displayName.replace(" ", "%20")}').json()

def getSkillsTop(daysBack: int):
    target_date = _getDaysBackDate(daysBack)
    collection = getSkillHubCollection()
    doc = collection.find_one({'saveDate': target_date})
    return doc['highscore'] if doc else None

def _saveXPTracker():
    response = requests.get('https://api.darkan.org/v1/highscores/remake?page=1&limit=9999')
    data = {'saveDate': _getCurrentDate(), 'highscore': response.json()}

    collection = getSkillHubCollection()
    collection.replace_one(
        {'saveDate': data['saveDate']},
        data,
        upsert=True
    )

    allPlayers = []
    for player in data['highscore']:
        allPlayers.append(player['displayName'])
        player_response = requests.get(f"https://api.darkan.org/v1/players/remake/{player['displayName']}")
        _savePlayerFile(player_response.json())


def _savePlayerFile(playerFile: dict):
    playerFile['saveDate'] = datetime.datetime.now()
    collection = getPlayerCollection()
    collection.insert_one(playerFile)

def _getLastUpdate() -> str:
    collection = getMetadataCollection()
    doc = collection.find_one({'lastUpdate': {'$exists': True}})
    return doc['lastUpdate'] if doc else "-1"

def _setLastUpdate(date: str):
   collection = getMetadataCollection()
   collection.replace_one(
       {'lastUpdate': {'$exists': True}},
       {'lastUpdate': date},
       upsert=True
   )

def _saveAllPlayers(allPlayers: list):
   collection = getMetadataCollection()
   collection.replace_one(
       {'allPlayers': {'$exists': True}},
       {'allPlayers': allPlayers},
       upsert=True
   )


def _savePlayerCount():
    collection = getMetadataCollection()
    doc = collection.find_one({'playerCountHistory': {'$exists': True}})
    if doc is None:
        new_doc = {
            'playerCountHistory': {
                _getCurrentDate(): getPlayerCount()
            }
        }
        collection.insert_one(new_doc)
    else:
        collection.update_one(
            {'playerCountHistory': {'$exists': True}},
            {'$set': {f'playerCountHistory.{_getCurrentDate()}': getPlayerCount()}}
        )

def getPlayerCountHistory() -> dict:
    collection = getMetadataCollection()
    doc = collection.find_one({'playerCountHistory': {'$exists': True}})
    return doc['playerCountHistory'] if doc else {}

def getAllPlayers() -> list:
   collection = getMetadataCollection()
   doc = collection.find_one({'allPlayers': {'$exists': True}})
   return doc['allPlayers'] if doc else []

def update():
    _saveXPTracker()
    _savePlayerCount()

def loopUpdate():
    while True:
        if _getLastUpdate() == _getCurrentDate():
            time.sleep(60 * 60)
            continue
        update()
        _setLastUpdate(_getCurrentDate())
        time.sleep(60 * 60 * 12)

