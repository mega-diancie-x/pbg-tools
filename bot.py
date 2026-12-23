import os
import sys
import traceback
import asyncio
import discord
from discord import app_commands
from typing import Literal, get_args
from math import floor, ceil
# import psycopg2
# from psycopg2.extras import RealDictCursor
import random
import json
import aiohttp

from src.database import init_db, reset_game, add_player, update_player, add_balance, get_balance, add_mega_energy, get_mega_energy, get_player, get_players, add_pokemon, update_pokemon, release_pokemon, faint_pokemon, revive_pokemon, add_extra_bp, add_item, add_exp, deposit_pokemon, withdraw_pokemon, get_pokemon, get_pokemon_by_player, get_player_party, remove_item, get_inventory, add_turn, update_turn, last_three_events, get_turns, get_current_turn

POKEAPI_BASE = "https://pokeapi.co/api/v2"

_cache = {}

turnCount = 1
# DATABASE_URL = os.environ.get("DATABASE_URL")

class MyClient(discord.Client):
    def __init__(self):
        super().__init__(intents=discord.Intents.default())
        self.tree = app_commands.CommandTree(self)

    async def setup_hook(self):
        init_db()
        await self.tree.sync()

client = MyClient()

# def get_db_connection():
    # return psycopg2.connect(DATABASE_URL, cursor_factory=RealDictCursor)

debugMode = False
typeList = ("Normal", "Fighting", "Flying", "Poison", "Ground", "Rock", "Bug", "Ghost", "Steel", "Fire", "Water", "Grass", "Electric", "Psychic", "Ice", "Dragon", "Dark", "Fairy", "N/A")

jsonNameSelect = Literal["Ancient Tomb", "Delta Stream", "Desert Ruins", "Desolate Land", "Fiery Path", "Granite Cave", "Island Cave", "Meteor Falls", "Mirage Island", "Mt Chimney", "Mt Pyre", "New Mauville", "Petalburg Woods", "Primordial Sea", "Rusturf Tunnel", "Safari Zone (Lucky)", "Safari Zone (Short Grass)", "Safari Zone (Tall Grass)", "Sea Mauville", "Shoal Cave", "Sky Pillar", "Spacetime Rift", "Weather Institute"]
jsonNameSelect2 = Literal["Route 101", "Route 102", "Route 103", "Route 105-109", "Route 110", "Route 111", "Route 113", "Route 116", "Route 117", "Route 118, 119, 123", "Route 120-121", "Route 124-127", "Route 128-129", "Route 130-134"]
jsonItemSelect = Literal["$ Ever Grande City", "$ Fallarbor_Verdanturf", "$ Littleroot Town", "$ Pacifidlog Town", "$ Regular", "$ Slateport_Lilycove"]
jsonSpawnSelect = Literal["$$ Item Spawn", "$$ Item Spawn EX"]
jsonNames1 = get_args(jsonNameSelect)
jsonNames2 = get_args(jsonNameSelect2)
jsonItemNames = get_args(jsonItemSelect)
jsonSpawnNames = get_args(jsonSpawnSelect)
jsonLocationRandom = ("!! Location Wheel",)
jsonNames = jsonNames1 + jsonNames2 + jsonItemNames + jsonSpawnNames + jsonLocationRandom
jsonFiles = {}

for i in jsonNames:
    jsonFiles[i] = open(i + ".json", "r")

jsonNames1 = jsonNames1 + ("N/A",)
jsonNames2 = jsonNames2 + ("N/A",)

battle1 = [
    app_commands.Choice(name="Drought", value=1),
    app_commands.Choice(name="Heavy Rain", value=2),
    app_commands.Choice(name="Desolate Land", value=3),
    app_commands.Choice(name="Primordial Sea", value=4),
    app_commands.Choice(name="Delta Stream", value=5)
]
battle2 = [
    app_commands.Choice(name="None", value=0),
    app_commands.Choice(name="Choice Band (+3 BP)", value=3),
    app_commands.Choice(name="Eviolite (+5 BP)", value=5),
    app_commands.Choice(name="Weakness Policy (x2 BP)", value=-1),
    app_commands.Choice(name="Bright Powder (-2 Enemy BP)", value=-2),
    app_commands.Choice(name="Soul Dew (+6 BP)", value=6)
]
battle3 = [
    app_commands.Choice(name="None", value=0),
    app_commands.Choice(name="Choice Band (+3 BP)", value=3),
    app_commands.Choice(name="Eviolite (+5 BP)", value=5),
    app_commands.Choice(name="Weakness Policy (x2 BP)", value=-1),
    app_commands.Choice(name="Bright Powder (-2 Enemy BP)", value=-2),
    app_commands.Choice(name="Soul Dew (+6 BP)", value=6)
]
battle4 = [
    app_commands.Choice(name="None", value=0),
    app_commands.Choice(name="X Attack (+2 BP)", value=2),
    app_commands.Choice(name="X Defense (-2 Enemy BP)", value=-2)
]

async def bp_calc(interaction: discord.Interaction, ally_bp: int, enemy_bp: int, ally_alpha: bool, enemy_alpha: bool, ally_pokemon: str, enemy_pokemon: str, ally_item_bonus: int = 0, enemy_item_bonus: int = 0, x_item: int = 0, weather: int = 0, inverse: bool = False, white_flute: bool = False):
    # (Base BP -> Mega Evolution) -> Weather -> Item -> Types -> Alpha
    checkDebug(interaction)
    try:
        weather = weather.value
    except AttributeError:
        weather = weather
    try:
        ally_item_bonus = ally_item_bonus.value
    except AttributeError:
        ally_item_bonus = ally_item_bonus
    try:
        enemy_item_bonus = enemy_item_bonus.value
    except AttributeError:
        enemy_item_bonus = enemy_item_bonus
    try:
        x_item = x_item.value
    except AttributeError:
        x_item = x_item

    baseAllyBP = ally_bp
    baseEnemyBP = enemy_bp

    ally_types = await getPokemonTypes(ally_pokemon)
    if ally_types is None:
        await interaction.response.send_message(f"Pokemon {ally_pokemon} not found.", ephemeral=True)
        return
    ally_type_1 = ally_types[0]
    ally_type_2 = ally_types[1] if len(ally_types) > 1 else "N/A"

    enemy_types = await getPokemonTypes(enemy_pokemon)
    if enemy_types is None:
        await interaction.response.send_message(f"Pokemon {enemy_pokemon} not found.", ephemeral=True)
        return
    enemy_type_1 = enemy_types[0]
    enemy_type_2 = enemy_types[1] if len(enemy_types) > 1 else "N/A"

    if ally_type_2 == "N/A":
        ally_type_2 = ""
    if enemy_type_2 == "N/A":
        enemy_type_2 = ""

    # Calculate Weather
    if weather == 1:
        if ally_type_1 == "Fire" or ally_type_2 == "Fire":
            ally_bp += 5
        if enemy_type_1 == "Fire" or enemy_type_2 == "Fire":
            enemy_bp += 5
    elif weather == 2:
        if ally_type_1 == "Water" or ally_type_2 == "Water":
            ally_bp += 5
        if enemy_type_1 == "Water" or enemy_type_2 == "Water":
            enemy_bp += 5
    elif weather == 3:
        if ally_type_1 == "Fire" or ally_type_2 == "Fire":
            ally_bp += 7
        elif ally_type_1 == "Water" or ally_type_2 == "Water":
            ally_bp = 1
        if enemy_type_1 == "Fire" or enemy_type_2 == "Fire":
            enemy_bp += 7
        elif enemy_type_1 == "Water" or enemy_type_2 == "Water":
            enemy_bp = 1
    elif weather == 4:
        if ally_type_1 == "Water" or ally_type_2 == "Water":
            ally_bp += 7
        elif ally_type_1 == "Fire" or ally_type_2 == "Fire":
            ally_bp = 1
        if enemy_type_1 == "Water" or enemy_type_2 == "Water":
            enemy_bp += 7
        elif enemy_type_1 == "Fire" or enemy_type_2 == "Fire":
            enemy_bp = 1
    elif weather == 5:
        if ally_type_1 == "Flying" or ally_type_2 == "Flying":
            ally_bp += 7
        if enemy_type_1 == "Flying" or enemy_type_2 == "Flying":
            enemy_bp += 7
    print(ally_bp, enemy_bp)

    # Calculate Item Bonuses
    if ally_item_bonus == -1:
        ally_bp *= 2
    elif ally_item_bonus == -2:
        enemy_bp -= 2
    else:
        ally_bp += ally_item_bonus
    if enemy_item_bonus == -1:
        enemy_bp *= 2
    elif enemy_item_bonus == -2:
        ally_bp -= 2
    else:
        enemy_bp += enemy_item_bonus

    # Calculate X Items
    if x_item == 2:
        ally_bp += 2
    elif x_item == -2:
        enemy_bp -= 2

    print(ally_bp, enemy_bp)

    # Calculate Type Effectiveness (with Inverse factored)
    # (1 = normal, 0 = weak, 2 = resist, 3 = immune)
    type1Interaction1 = PokemonTypeEffectiveness(ally_type_1, 0, enemy_type_1, inverse)
    type1Interaction2 = PokemonTypeEffectiveness(ally_type_1, 0, enemy_type_2, inverse)
    type2Interaction1 = PokemonTypeEffectiveness(ally_type_2, 0, enemy_type_1, inverse)
    type2Interaction2 = PokemonTypeEffectiveness(ally_type_2, 0, enemy_type_2, inverse)
    # typeEffectivenessConvert() turns interaction values (which are the pokemon's offenses of one type) into multipliers
    type1Offensive = typeEffectivenessConvert(type1Interaction1[1], type1Interaction2[1])
    type2Offensive = typeEffectivenessConvert(type2Interaction1[1], type2Interaction2[1])
    if ally_type_2 == "":
        type2Offensive = -100
    allyOffensive = max(type1Offensive, type2Offensive)
    type1Defensive = typeEffectivenessConvert(type1Interaction1[0], type2Interaction1[0])
    type2Defensive = typeEffectivenessConvert(type1Interaction2[0], type2Interaction2[0])
    if enemy_type_2 == "":
        type2Defensive = -100
    enemyOffensive = max(type1Defensive, type2Defensive)
    ally_bp *= allyOffensive
    enemy_bp *= enemyOffensive
    if ally_bp < 1:
        ally_bp = 1
    if enemy_bp < 1:
        enemy_bp = 1

    print(ally_bp, enemy_bp)

    # Calculate Alpha
    if ally_alpha:
        ally_bp *= 1.2
    if enemy_alpha:
        enemy_bp *= 1.2

    print(ally_bp, enemy_bp)
    leagueBP = ally_bp

    whiteFluteActivated = False

    # BP Adjustments
    bpRatio = (ally_bp / enemy_bp)
    ally_bp *= (bpRatio ** (2 ** 0.5))
    ally_bp = round(ally_bp)
    enemy_bp = round(enemy_bp)
    if ally_bp < 1:
        ally_bp = 1
    if enemy_bp < 1:
        enemy_bp = 1
    if white_flute:
        if random.randint(1, 8) == 1:
            ally_bp = round(ally_bp * 1.5)
            whiteFluteActivated = True
    await interaction.followup.send(f'Allied BP: {ally_bp} (Base BP: {baseAllyBP})\nEnemy BP: {enemy_bp} (Base BP: {baseEnemyBP})\nAllied Win Rate: {round(ally_bp / (ally_bp + enemy_bp) * 100, 2)}%\nLeague BP: {leagueBP}')
    if white_flute and whiteFluteActivated:
        await interaction.followup.send("White Flute activated! Allied BP was increased by 50%!")
    return [ally_bp, enemy_bp, leagueBP]

async def fetch_pokemon(identifier):
    if identifier in _cache:
        return _cache[identifier]
    async with aiohttp.ClientSession() as session:
        async with session.get(f"{POKEAPI_BASE}/pokemon/{identifier}") as resp:
            if resp.status != 200:
                return None
            data = await resp.json()
            _cache[identifier] = data
            return data

async def getPokemonTypes(identifier):
    pokemon = await fetch_pokemon(identifier)
    types = [type["type"]["name"].capitalize() for type in pokemon["types"]]
    return types

def readEnemyJson(name, enemy):
    with open("json/" + name + ".json", "r") as file:
        data = json.load(file)
        return data[enemy]

async def getBST(pokemon):
    pokeapi = await fetch_pokemon(pokemon)
    bst = 0
    for i in pokeapi["stats"]:
        bst += i["base_stat"]
    return bst

def getRandomFromJson(name, k):
    global jsonFiles
    jsonFiles[name].seek(0)
    file = json.load(jsonFiles[name])
    entries = file["wheels"][0]["wheelConfig"]["entries"]
    entryText = [entry["text"] for entry in entries]
    entryWeight = [entry.get("weight", 1) for entry in entries]
    if k == 1:
        return random.choices(entryText, weights=entryWeight, k=k)[0]
    return random.choices(entryText, weights=entryWeight, k=k)

def getJsonEntries(name):
    global jsonFiles
    jsonFiles[name].seek(0)
    file = json.load(jsonFiles[name])
    entries = file["wheels"][0]["wheelConfig"]["entries"]
    entryText = [entry["text"] for entry in entries]
    return entryText
    
def checkDebug(interaction: discord.Interaction):
    global debugMode
    if debugMode:
        if interaction.user.id in [977110493057658921, 1391335335450902640]:
            return
        else:
            raise Exception("Debug mode is on.")


async def checkOwner(interaction: discord.Interaction):
    if interaction.user.id not in [977110493057658921, 1391335335450902640]:
        if interaction.response.is_done():
            await interaction.followup.send("You are not the owner of this bot.", ephemeral=True)
        await interaction.response.send_message("You are not the owner of this bot.", ephemeral=True)
        return False
    else:
        return True

def PokemonTypeEffectiveness(attackingType, mode, defendingType = "", inverse = False):
    # Mode 0: Determine interaction type (1 = normal, 0 = weak, 2 = resist, 3 = immune)
    # Mode 1: Query a type's offensive relationships
    # Mode 2: Query a type's defensive relationships
    # Mode 3: Show the entire type chart
    # Defensive interactions only
    weaknesses = {
        "Normal": ["Fighting"],
        "Fighting": ["Flying", "Psychic", "Fairy"],
        "Flying": ["Rock", "Electric", "Ice"],
        "Poison": ["Ground", "Psychic"],
        "Ground": ["Water", "Grass", "Ice"],
        "Rock": ["Fighting", "Ground", "Steel", "Water", "Grass"],
        "Bug": ["Flying", "Rock", "Fire"],
        "Ghost": ["Ghost", "Dark"],
        "Steel": ["Fighting", "Ground", "Fire"],
        "Fire": ["Ground", "Rock", "Water"],
        "Water": ["Grass", "Electric"],
        "Grass": ["Flying", "Poison", "Bug", "Fire", "Ice"],
        "Electric": ["Ground"],
        "Psychic": ["Bug", "Ghost", "Dark"],
        "Ice": ["Fighting", "Rock", "Steel", "Fire"],
        "Dragon": ["Ice", "Dragon", "Fairy"],
        "Dark": ["Fighting", "Bug", "Fairy"],
        "Fairy": ["Poison", "Steel"]
    }
    resistances = {
        "Normal": [],
        "Fighting": ["Rock", "Bug", "Dark"],
        "Flying": ["Fighting", "Bug", "Grass"],
        "Poison": ["Fighting", "Poison", "Grass", "Bug", "Fairy"],
        "Ground": ["Poison", "Rock"],
        "Rock": ["Normal", "Fire", "Poison", "Flying"],
        "Bug": ["Fighting", "Ground", "Grass"],
        "Ghost": ["Poison", "Bug"],
        "Steel": ["Normal", "Grass", "Ice", "Flying", "Psychic", "Bug", "Rock", "Dragon", "Steel", "Fairy"],
        "Fire": ["Bug", "Steel", "Fire", "Grass", "Ice", "Fairy"],
        "Water": ["Steel", "Fire", "Water", "Ice"],
        "Grass": ["Ground", "Water", "Grass", "Electric"],
        "Electric": ["Flying", "Steel", "Electric"],
        "Psychic": ["Fighting", "Psychic"],
        "Ice": ["Ice"],
        "Dragon": ["Fire", "Water", "Grass", "Electric"],
        "Dark": ["Ghost", "Dark"],
        "Fairy": ["Fighting", "Bug", "Dark"]
    }
    immunities = {
        "Normal": ["Ghost"],
        "Fighting": [],
        "Flying": ["Ground"],
        "Poison": [],
        "Ground": ["Electric"],
        "Rock": [],
        "Bug": [],
        "Ghost": ["Normal", "Fighting"],
        "Steel": ["Poison"],
        "Fire": [],
        "Water": [],
        "Grass": [],
        "Electric": [],
        "Psychic": [],
        "Ice": [],
        "Dragon": [],
        "Dark": ["Psychic"],
        "Fairy": ["Dragon"]
    }
    if mode == 0:
        results = []
        if attackingType == "" or defendingType == "":
            return [1, 1]
        if defendingType in weaknesses.get(attackingType, []):
            results.append((0 if not inverse else 2))
        elif defendingType in resistances.get(attackingType, []):
            results.append((2 if not inverse else 0))
        elif defendingType in immunities.get(attackingType, []):
            results.append((3 if not inverse else 0))
        else:
            results.append(1)
        if attackingType in weaknesses.get(defendingType, []):
            results.append((0 if not inverse else 2))
        elif attackingType in resistances.get(defendingType, []):
            results.append((2 if not inverse else 0))
        elif attackingType in immunities.get(defendingType, []):
            results.append((3 if not inverse else 0))
        else:
            results.append(1)
        return results
    elif mode == 1:
        strong = []
        resisted = []
        immuned = []
        for type in weaknesses:
            if attackingType in weaknesses.get(type, []):
                strong.append(type)
            elif attackingType in resistances.get(type, []):
                resisted.append(type)
            elif attackingType in immunities.get(type, []):
                immuned.append(type)
        return [strong, resisted, immuned]
    elif mode == 2:
        return [weaknesses.get(attackingType, ""), resistances.get(attackingType, ""), immunities.get(attackingType, "")]
    elif mode == 3:
        return

def typeEffectivenessConvert(interaction1, interaction2 = 1):
    multiplier = 1
    if max(interaction1, interaction2) == 3:
        multiplier = (9/11)**2
    elif max(interaction1, interaction2) == 0:
        multiplier = ((21**0.5)/3)**2
    elif interaction1 * interaction2 == 0:
        if interaction1 + interaction2 == 2:
            multiplier = 1
        else:
            multiplier = ((21**0.5)/3) # 1.6
    elif max(interaction1, interaction2) == 2:
        if interaction1 + interaction2 == 4:
            multiplier = (9/11)**2
        else:
            multiplier = 9/11
    else:
        assert interaction1 * interaction2 == 1
        multiplier = 1
    return multiplier

async def shiny_alpha_roll(interaction: discord.Interaction, shiny_charm: bool = False, glimmering_charm: bool = False, sparkling_power: int = 0, alpha_power: int = 0):
    if sparkling_power < 0 or sparkling_power > 3 or alpha_power < 0 or alpha_power > 3:
        await interaction.response.send_message("Sparkling Power and Alpha Power must be between 0 and 3.", ephemeral=True)
        return
    try: 
        await interaction.response.defer()
    except:
        pass
    # Calculate probabilities
    shinyProbability = 0.02
    alphaProbability = 0.15

    # Apply charms and powers
    if shiny_charm:
        shinyProbability = 0.05

    if sparkling_power > 0:
        shinyProbability *= sparkling_power * 2
    if alpha_power > 0:
        alphaProbability = 2**(alpha_power - 1) * 0.25

    if glimmering_charm:
        alphaProbability *= 2
    if alphaProbability > 1:
        alphaProbability = 1
    if alphaProbability > 0.8 and alpha_power < 3:
        alphaProbability = 0.8
    # Roll for shiny
    shinyRoll = random.random()
    shinyResult = shinyRoll < shinyProbability

    # Roll for alpha
    alphaRoll = random.random()
    alphaResult = alphaRoll < alphaProbability

    # Prepare response
    response = f"Shiny Roll: {'Success!' if shinyResult else 'Failed.'} (Probability: {shinyProbability:.2%})\n"
    response += f"Alpha Roll: {'Success!' if alphaResult else 'Failed.'} (Probability: {alphaProbability:.2%})"
    await interaction.followup.send(response)

def check_item(player_id, itemName):
    inventory = get_inventory(player_id)
    for item in inventory:
        if item[2] >= 1 and item[1] == itemName:
            return True
    return False

def get_item_quantity(inventory, item):
    for i in inventory:
        if i[1] == item:
            return i[2]
    return 0
        
def get_level_cap(pokemon):
    level_cap = 10
    inventory = get_inventory(pokemon[2])
    level_cap += 2 * (get_item_quantity(get_inventory(pokemon[2]), "Macho Brace"))
    return level_cap
    
@client.event
async def on_ready():
    await client.change_presence(
        activity=discord.Activity(
            type=discord.ActivityType.playing, 
            name="Pokemon Legends: Diancie"
        ),
        status=discord.Status.idle
    )
    print(f'Logged in as {client.user} (ID: {client.user.id})')
    print('------')

@client.tree.error
async def on_app_command_error(interaction: discord.Interaction, error: app_commands.AppCommandError):
    # Check if a command is on cooldown
    if isinstance(error, app_commands.CommandOnCooldown):
        await interaction.response.send_message(f"Wait {error.retry_after:.2f}s before trying again.", ephemeral=True)
    elif isinstance(error, app_commands.MissingPermissions):
        await interaction.response.send_message("You don't have the permissions to do that.", ephemeral=True)
    elif isinstance(error, app_commands.BotMissingPermissions):
        await interaction.response.send_message("The bot does not have sufficient permissions.", ephemeral=True)
    elif isinstance(error, app_commands.CommandNotFound):
        await interaction.response.send_message("Command not found.", ephemeral=True)
    else:
        # Default error response
        tb = traceback.format_exception(type(error), error, error.__traceback__)
        try:
            await interaction.response.defer()
        except:
            pass
        finally:
            tb_str = ''.join(tb)
        tb_str = tb_str[-1500:] if len(tb_str) > 1500 else tb_str
        await interaction.followup.send(f"Sorry! An error occurred: \n ```{tb_str}```")
        print(tb)
        raise error


@client.tree.command(name="db_reset", description="Reset the game")
async def reset(interaction: discord.Interaction, confirm: bool = False):
    if not await checkOwner(interaction):
        return
    if confirm:
        reset_game()
        init_db()
        await interaction.response.send_message("Game reset.")
    else:
        await interaction.response.send_message("Are you sure you want to reset the game? This will delete all data. Use `/db_reset confirm: True` to confirm.", ephemeral=True)

@client.tree.command(name="db_add_player", description="Add a player to the game")
async def add_new_player(interaction: discord.Interaction, name: str):
    if not await checkOwner(interaction):
        return
    add_player(name)
    await interaction.response.send_message(f"Player {name} has been added to the game.")

@client.tree.command(name="db_update_player", description="Update a player's name")
async def update_player_name(interaction: discord.Interaction, player_id: int, name: str):
    if not await checkOwner(interaction):
        return
    update_player(player_id, name=name)
    await interaction.response.send_message(f"Player {player_id} has been updated to {name}.")

@client.tree.command(name="db_add_balance", description="Add balance to a player")
async def add_player_balance(interaction: discord.Interaction, player_id: int, amount: int):
    if not await checkOwner(interaction):
        return
    add_balance(player_id, amount)
    if amount > 0:
        await interaction.response.send_message(f"Added {amount} Pokedollars to player {player_id}.")
    else:
        await interaction.response.send_message(f"Removed {-amount} Pokedollars from player {player_id}.")

@client.tree.command(name="db_get_balance", description="Get a player's balance")
async def get_player_balance(interaction: discord.Interaction, player_id: int):
    balance = get_balance(player_id)
    await interaction.response.send_message(f"Player {player_id} has {balance} Pokedollars.")

@client.tree.command(name="db_exchange_item", description="Exchange an item for Pokedollars")
async def exchange_item_for_balance(interaction: discord.Interaction, player_id: int, item_name: str, price: int, quantity: int = 1):
    if not await checkOwner(interaction):
        return
    add_item(item_name, quantity, player_id)
    add_balance(player_id, -price * quantity)
    await interaction.response.send_message(f"Exchanged {quantity} {item_name} for {price * quantity} Pokedollars.")

@client.tree.command(name="db_add_mega_energy", description="Add Mega Energy to a player")
async def add_player_mega_energy(interaction: discord.Interaction, player_id: int, amount: int = 1):
    if not await checkOwner(interaction):
        return
    add_mega_energy(player_id, amount)
    await interaction.response.send_message(f"Added {amount} Mega Energy to player {player_id}.")

@client.tree.command(name="db_show_players", description="Show all players")
async def show_all_players(interaction: discord.Interaction):
    await interaction.response.send_message("Sending...", ephemeral=True)
    players = get_players()
    for player in players:
        await interaction.channel.send(f"Player {player[0]}: {player[1]} - Pokedollars: {player[2]}, Mega Energy: {player[3]}")

@client.tree.command(name="db_add_pokemon", description="Add a pokemon to a player")
async def add_new_pokemon(interaction: discord.Interaction, name: str, player_id: int, bst: int = 0, rare: int = 0, exp: int = 0, shiny: bool = False, alpha: bool = False, held_item: str = "None", fainted: bool = False, party: bool = True):
    if not await checkOwner(interaction):
        return
    pokemon = await fetch_pokemon(name)
    if pokemon is None:
        await interaction.response.send_message(f"Pokemon {name} not found.", ephemeral=True)
        return
    if bst == 0:  
        bst = ceil(max(await getBST(name) - 199, 0)/25) + 1
    add_pokemon(name, player_id, bst, rare, exp, shiny, alpha, held_item, fainted, party)
    await interaction.response.send_message(f"Pokemon {name} has been added to player {player_id}.")

@client.tree.command(name="db_update_pokemon", description="Update a pokemon's details")
async def update_pokemon_details(interaction: discord.Interaction, pokemon_id: int, name: str = None, player_id: int = None, bst: int = None, rare: int = None, exp: int = None, shiny: bool = None, alpha: bool = None, held_item: str = None):
    if not await checkOwner(interaction):
        return
    update_pokemon(pokemon_id, name, player_id, bst, rare, exp, shiny, alpha, held_item)
    await interaction.response.send_message(f"Pokemon {pokemon_id} has been updated.")

@client.tree.command(name="db_release_pokemon", description="Release a pokemon")
async def release_pokemon_from_player(interaction: discord.Interaction, pokemon_id: int):
    if not await checkOwner(interaction):
        return
    release_pokemon(pokemon_id)
    await interaction.response.send_message(f"Pokemon {pokemon_id} has been released.")

@client.tree.command(name="db_faint_pokemon", description="Faint a pokemon")
async def faint_pokemon_from_player(interaction: discord.Interaction, pokemon_id: int):
    if not await checkOwner(interaction):
        return
    faint_pokemon(pokemon_id)
    await interaction.response.send_message(f"Pokemon {pokemon_id} has fainted.")

@client.tree.command(name="db_revive_pokemon", description="Revive a pokemon")
async def revive_pokemon_from_player(interaction: discord.Interaction, pokemon_id: int):
    if not await checkOwner(interaction):
        return
    revive_pokemon(pokemon_id)
    await interaction.response.send_message(f"Pokemon {pokemon_id} has been revived.")

@client.tree.command(name="db_add_extra_bp", description="Add extra BP to a pokemon")
async def add_extra_bp_to_pokemon(interaction: discord.Interaction, pokemon_id: int, rare: int = 3):
    if not await checkOwner(interaction):
        return
    add_extra_bp(pokemon_id, rare)
    await interaction.response.send_message(f"Added extra BP to pokemon {pokemon_id}.")

@client.tree.command(name="db_add_item", description="Add an item to a player")
async def add_item_to_player(interaction: discord.Interaction, name: str, quantity: int, player_id: int):
    if not await checkOwner(interaction):
        return
    add_item(name, quantity, player_id)
    await interaction.response.send_message(f"Added {quantity} {name} to player {player_id}.")

@client.tree.command(name="db_remove_item", description="Remove an item from a player")
async def remove_item_from_player(interaction: discord.Interaction, name: str, quantity: int, player_id: int):
    if not await checkOwner(interaction):
        return
    remove_item(name, quantity, player_id)
    await interaction.response.send_message(f"Removed {quantity} {name} from player {player_id}.")

@client.tree.command(name="db_hold_item", description="Hold an item for a pokemon")
async def hold_item_for_pokemon(interaction: discord.Interaction, pokemon_id: int, item_name: str):
    if not await checkOwner(interaction):
        return
    update_pokemon(pokemon_id, held_item=item_name)
    remove_item(item_name, 1, get_pokemon(pokemon_id)[2])
    await interaction.response.send_message(f"Pokemon {pokemon_id} is now holding {item_name}.")

@client.tree.command(name="db_remove_held_item", description="Remove an item from a pokemon")
async def remove_held_item_from_pokemon(interaction: discord.Interaction, pokemon_id: int):
    if not await checkOwner(interaction):
        return
    pokemon = get_pokemon(pokemon_id)
    add_item(pokemon[8], 1, pokemon[2])
    update_pokemon(pokemon_id, held_item="None")
    await interaction.response.send_message(f"Removed {pokemon[8]} from pokemon {pokemon_id}.")
    
@client.tree.command(name="db_add_exp", description="Add exp to a pokemon")
async def add_exp_to_pokemon(interaction: discord.Interaction, pokemon_id: int, exp: int = 1):
    if not await checkOwner(interaction):
        return
    add_exp(pokemon_id, exp)
    await interaction.response.send_message(f"Added {exp} exp to pokemon {pokemon_id}.")

@client.tree.command(name="db_deposit_pokemon", description="Deposit a pokemon")
async def deposit_pokemon_from_player(interaction: discord.Interaction, pokemon_id: int):
    if not await checkOwner(interaction):
        return
    deposit_pokemon(pokemon_id)
    await interaction.response.send_message(f"Pokemon {pokemon_id} has been deposited.")

@client.tree.command(name="db_withdraw_pokemon", description="Withdraw a pokemon")
async def withdraw_pokemon_from_player(interaction: discord.Interaction, pokemon_id: int):
    if not await checkOwner(interaction):
        return
    withdraw_pokemon(pokemon_id)

@client.tree.command(name="db_get_pokemon", description="Get a pokemon's details")
async def get_pokemon_details(interaction: discord.Interaction, pokemon_id: int):
    pokemon = get_pokemon(pokemon_id)
    await interaction.response.send_message(f"Pokemon {pokemon_id}: {pokemon[1]} - Player ID: {pokemon[2]}, BST: {pokemon[3]}, Extra BP: {pokemon[4]}, EXP: {pokemon[5]}, Shiny: {pokemon[6]}, Alpha: {pokemon[7]}, Held Item: {pokemon[8]}, Fainted: {pokemon[9]}, In Party: {pokemon[10]}")

@client.tree.command(name="db_get_pokemon_by_player", description="Get all pokemon of a player")
async def get_pokemon_by_player_id(interaction: discord.Interaction, player_id: int):
    await interaction.response.send_message("Sending...", ephemeral=True)
    pokemon = get_pokemon_by_player(player_id)
    for p in pokemon:
        await interaction.channel.send(f"Pokemon {p[0]}: {p[1]} - Player ID: {p[2]}, BST: {p[3]}, Extra BP: {p[4]}, EXP: {p[5]}, Shiny: {p[6]}, Alpha: {p[7]}, Held Item: {p[8]}, Fainted: {p[9]}, In Party: {p[10]}")
    if p is None:
        await interaction.followup.send(f"Player {player_id} has no pokemon.")

@client.tree.command(name="db_get_player_party", description="Get a player's party")
async def get_player_party_details(interaction: discord.Interaction, player_id: int):
    await interaction.response.send_message("Sending...", ephemeral=True)
    pokemon = get_player_party(player_id)
    for p in pokemon:
        await interaction.channel.send(f"Pokemon {p[0]}: {p[1]} - Player ID: {p[2]}, BST: {p[3]}, Extra BP: {p[4]}, EXP: {p[5]}, Shiny: {p[6]}, Alpha: {p[7]}, Held Item: {p[8]}, Fainted: {p[9]}, In Party: {p[10]}")
    if p is None:
        await interaction.followup.send(f"Player {player_id} has no pokemon in their party.")

@client.tree.command(name="db_get_player", description="Get a player's details")
async def get_player_details(interaction: discord.Interaction, player_id: int):
    player = get_player(player_id)
    await interaction.response.send_message(f"Player {player[0]}: {player[1]} - Pokedollars: {player[2]}, Mega Energy: {player[3]}")

@client.tree.command(name="db_mega_evolve", description="Mega Evolve a pokemon")
async def mega_evolve_pokemon(interaction: discord.Interaction, pokemon_id: int):
    pokemon = get_pokemon(pokemon_id)
    if await fetch_pokemon(pokemon[1] + "-mega") is None:
        await interaction.response.send_message(f"Pokemon {pokemon[1]} cannot mega evolve.", ephemeral=True)
        return
    if not await checkOwner(interaction):
        return
    if get_mega_energy(pokemon[2]) == 0:
        await interaction.response.send_message("Player does not have enough Mega Energy.", ephemeral=True)
        return
    # pokeapi = await fetch_pokemon(pokemon[1] + "-mega")
    bst = ceil(max(await getBST(pokemon[1] + "-mega") - 199, 0)/25) + 1
    update_pokemon(pokemon_id, name=pokemon[1] + "-Mega", bst=bst)
    add_mega_energy(pokemon[2], -1)
    await interaction.response.send_message(f"Pokemon {pokemon_id} has been mega evolved.")

@client.tree.command(name="db_quit_mega", description="Quit Mega Evolution")
async def quit_mega_evolution(interaction: discord.Interaction, pokemon_id: int):
    if not await checkOwner(interaction):
        return
    pokemon = get_pokemon(pokemon_id)
    # pokeapi = await fetch_pokemon(pokemon[1].replace("-Mega", ""))
    bst = ceil(max(await getBST(pokemon[1].replace("-Mega", "")) - 199, 0)/25) + 1
    update_pokemon(pokemon_id, name=pokemon[1].replace("-Mega", ""), bst=bst)
    await interaction.response.send_message(f"Pokemon {pokemon_id} has quit Mega Evolution.")

@client.tree.command(name="db_show_inventory", description="Show a player's inventory")
async def show_player_inventory(interaction: discord.Interaction, player_id: int):
    inventory = get_inventory(player_id)
    text = ""
    for item in inventory:
        text += f"{item[1]} x{item[2]}\n"
    embed = discord.Embed(title=f"Player {player_id}'s Inventory", description=text)
    await interaction.response.send_message(embed=embed)
        

@client.tree.command(name="db_get_turns", description="Show the turns of the game")
async def get_all_turns(interaction: discord.Interaction):
    turns = get_turns()
    text = ""
    for turn in turns:
        text += f"\nTurn {turn[0]} - Event: {turn[1]}, Weather: {turn[2]}" + (f", Special Event: {turn[3]}" if turn[3] else "")
    embed = discord.Embed(title="Turn History", description=text)
    await interaction.response.send_message(embed=embed)

@client.tree.command(name="db_current_turn", description="Show the current turn of the game")
async def get_turn_now(interaction: discord.Interaction):
    turn = get_current_turn()
    await interaction.response.send_message(f"Turn {turn[0]} - Event: {turn[1]}, Weather: {turn[2]}" + ( f", Special Event: {turn[3]}" if turn[3] else f""))

@client.tree.command(name="db_modify_turn", description="Modify the turn of the game")
async def modify_turn(interaction: discord.Interaction, turn_id: int, event: str = None, weather: str = None, special_event: str = None):
    if not await checkOwner(interaction):
        return
    update_turn(turn_id, event, weather, special_event)
        

@client.tree.command(name="gamerules", description="Get a simple walkthrough of the game rules")
async def gamerules(interaction: discord.Interaction):
    checkDebug(interaction)
    await interaction.response.send_message("https://cdn.discordapp.com/attachments/1472857386346872956/1510612170793025658/image.png?ex=6a1d72b7&is=6a1c2137&hm=6405c8afd4af28e192a0d7f4618d0f674bd926db201562c82c66778fb9388257&")
@client.tree.command(name="debug", description="Toggle debug mode")
async def debug(interaction: discord.Interaction):
    if interaction.user.id != 977110493057658921:
        await interaction.response.send_message("You are not the owner of this bot.", ephemeral=True)
        raise Exception("Not the owner.")
    global debugMode
    debugMode = not debugMode
    await interaction.response.send_message(f"Debug mode is now {'on' if debugMode else 'off'}")

@client.tree.command(name="encounter", description="Roll Pokemon Encounters")
@app_commands.describe(location="The location to roll for", route="The route to roll for (used to circumvent 25 choices limit)", red_flute="Whether the Red Flute is active (Default: False)", shiny_charm="Whether the Shiny Charm is active (Default: False)", glimmering_charm="Whether the Glimmering Charm is active (Default: False)", sparkling_power="Sparkling Power level (0-3) (Default: 0)", alpha_power="Alpha Power level (0-3) (Default: 0)")
async def encounter(interaction: discord.Interaction, location: Literal[*jsonNames1], route: Literal[*jsonNames2], count: int = 1, red_flute: bool = False, shiny_charm: bool = False, glimmering_charm: bool = False, sparkling_power: int = 0, alpha_power: int = 0, db_player: int = -1):
    checkDebug(interaction)
    pokemon = []
    if location == "N/A" and route == "N/A":
        await interaction.response.send_message("You must specify a location or route.", ephemeral=True)
        return
    for i in range(count): 
        await shiny_alpha_roll(interaction, shiny_charm=shiny_charm, glimmering_charm=glimmering_charm, sparkling_power=sparkling_power, alpha_power=alpha_power)
        if location == "N/A":
            pokemon.append(getRandomFromJson(route, 1))
        else:
            pokemon.append(getRandomFromJson(location, 1))
    pokemon_str = "\n".join(pokemon) if count > 1 else pokemon[0]
    await interaction.followup.send(f"Encountered: {pokemon_str}")
    heartScale = random.randint(1, 10)
    if red_flute:
        heartScale = random.randint(1, 8)
    if heartScale == 1:
        await interaction.followup.send("Heart Scale obtained!" +  (" (Red Flute)" if red_flute else ""))
        if db_player != -1:
            add_item("Heart Scale", 1, db_player)
    if red_flute:
        if random.randint(1, 3) < 3:
            return
        await interaction.followup.send("Red Flute activated!")
        await shiny_alpha_roll(interaction, shiny_charm=shiny_charm, glimmering_charm=glimmering_charm, sparkling_power=sparkling_power, alpha_power=alpha_power)
        if location == "N/A":
            await interaction.followup.send(f"Encountered: {getRandomFromJson(route, 1)}")
        else:
            await interaction.followup.send(f"Encountered: {getRandomFromJson(location, 1)}")

@client.tree.command(name="item", description="Roll Item Encounters")
@app_commands.describe(location="The town/city to roll items for", blue_flute="Whether the Blue Flute is active (Default: False)")
async def item(interaction: discord.Interaction, location: Literal[*jsonItemNames], count: int = 1, blue_flute: bool = False, db_player: int = 1):
    checkDebug(interaction)
    item = []
    for i in range(count):
        item.append(getRandomFromJson(location, 1))
    if db_player != -1:
        for i in item:
            if i != "Nothing":
                add_item(i, 1, db_player)
    item_str = "\n".join(item) if count > 1 else item[0]
    await interaction.response.send_message(f"Item: {item_str}")
    bottleCap = random.randint(1, 10)
    if blue_flute:
        bottleCap = random.randint(1, 8)
    if bottleCap == 1:
        await interaction.followup.send("Bottle Cap obtained!" +  (" (Blue Flute)" if blue_flute else ""))
        if db_player != -1:
            add_item("Bottle Cap", 1, db_player)
    if blue_flute:
        if random.randint(1, 4) < 4:
            return
        await interaction.followup.send("Blue Flute activated!")
        extra = getRandomFromJson(location, 1)
        await interaction.followup.send("Item: " + extra)
        if db_player != -1:
            if extra != "Nothing":
                add_item(extra, 1, db_player)

@client.tree.command(name="secret", description="Roll secret location loot")
async def secret(interaction: discord.Interaction, count: int = 1, db_player: int = -1):
    checkDebug(interaction)
    item = []
    item_name = ["Nothing", "Rotom Bike", "Ultra Ball", "Master Ball", "Rare Candy", "EXP Share", "Lucky Egg", "Choice Band", "Shiny Charm", "Glimmering Charm", "Stardust", "Star Piece", "Secret Pokemon"]
    item_weights = [3.5, 1, 1, 1, 1, 1, 1, 1, 0.5, 0.5, 2, 1, 0.6]
    for i in range(count):
        item.append(random.choices(item_name, weights=item_weights, k=1)[0])
    if db_player != -1:
        for i in item:
            if i != "Nothing" and i != "Secret Pokemon":
                add_item(i, 1, db_player)
    item_str = "\n".join(item) if count > 1 else item[0]
    await interaction.response.send_message("Secret Location Loot: " + item_str)

@client.tree.command(name="itemspawn", description="Roll Items for Item Spawn")
async def itemspawn(interaction: discord.Interaction, type: Literal[*jsonSpawnNames], count: int = 1, db_player: int = -1):
    checkDebug(interaction)
    item = []
    for i in range(count):
        item.append(getRandomFromJson(type, 1))
    if db_player != -1:
        for i in item:
            add_item(i, 1, db_player)
    item_str = "\n".join(item) if count > 1 else item[0]
    await interaction.response.send_message(f"Item Spawn: {item_str}")

@client.tree.command(name="location", description="Location Wheel")
async def location(interaction: discord.Interaction, count: int = 1):
    checkDebug(interaction)
    location = []
    for i in range(count):
        location.append(getRandomFromJson("!! Location Wheel", 1))
    location_str = "\n".join(location) if count > 1 else location[0]
    await interaction.response.send_message(f"Location(s): {location_str}")

# frontier_group = app_commands.Group(name="frontier", description="Battle Frontier")

frontierBrains = {
    "Noland": [22, 31],
    "Greta": [22, 32],
    "Tucker": [23, 32],
    "Lucy": [23, 32],
    "Spenser": [24, 32],
    "Brandon": [25, 34],
    "Anabel": [27, 36]
}
frontierList = list(frontierBrains.keys())
frontierBP = list(frontierBrains.values())

@client.tree.command(name="frontier_silver", description="Battle Frontier (Silver Print)")
async def silver_frontier(interaction: discord.Interaction):
    checkDebug(interaction)
    brain = random.choice(frontierList)
    await interaction.response.send_message(f"Battle Frontier (Silver Print): {brain}")
    pokemons = {
        "Greta": ["Heracross", "Umbreon", "Shedinja"],
        "Tucker": ["Charizard", "Swampert", "Salamence"],
        "Lucy": ["Seviper", "Shuckle", "Milotic"],
        "Spenser": ["Crobat", "Slaking", "Lapras"],
        "Brandon": ["Regirock", "Registeel", "Regice"],
        "Anabel": ["Alakazam", "Entei", "Snorlax"]
    }
    if brain == "Noland":
        possiblePokemon = list(set(range(1, 387)) - {150, 151, 249, 250, 251, 382, 383, 384, 385, 386})
        await interaction.followup.send(f"Pokemon: {dict(await fetch_pokemon(random.choice(possiblePokemon)))['name']} ({frontierBrains[brain][0]} BP)")
    else:
        await interaction.followup.send(f"Pokemon: {random.choice(pokemons[brain])} ({frontierBrains[brain][0]} BP")

@client.tree.command(name="frontier_gold", description="Battle Frontier (Gold Print)")
async def gold_frontier(interaction: discord.Interaction, brain: Literal[*frontierList]):
    checkDebug(interaction)
    await interaction.response.send_message(f"Battle Frontier (Gold Print): {brain}")
    pokemons = {
        "Greta": ["Gengar", "Umbreon", "Breloom"],
        "Tucker": ["Latias", "Swampert", "Metagross"],
        "Lucy": ["Seviper", "Steelix", "Gyarados"],
        "Spenser": ["Arcanine", "Slaking", "Suicune"],
        "Brandon": ["Articuno", "Zapdos", "Moltres"],
        "Anabel": ["Raikou", "Latios", "Snorlax"]
    }
    if brain == "Noland":
        possiblePokemon = list(set(range(1, 387)) - {150, 151, 249, 250, 251, 382, 383, 384, 385, 386})
        await interaction.followup.send(f"Pokemon: {dict(await fetch_pokemon(random.choice(possiblePokemon)))['name']} ({frontierBrains[brain][1]} BP)")
    else:
        await interaction.followup.send(f"Pokemon: {random.choice(pokemons[brain])} ({frontierBrains[brain][1]} BP)")

@client.tree.command(name="frontier_reward", description="Battle Frontier Rewards")
async def frontier_reward(interaction: discord.Interaction, brain: Literal[*frontierList], print: Literal["Silver", "Gold"], db_player: int = -1):
    checkDebug(interaction)
    silverRewards = [
        ["Rotom Bike", "EXP Candy L", "EXP Candy XL", "Rare Candy", "Lucky Egg", "Weakness Policy", "Eviolite"],
        ["EXP Candy XL", "Rare Candy", "Lucky Egg", "Weakness Policy", "Choice Band", "Eviolite", "Comet Shard"],
        ["Rare Candy", "Lucky Egg", "Weakness Policy", "Choice Band", "Eviolite", "Comet Shard"]
    ]
    silverRewardWeights = [
        [9, 15, 25, 15, 12, 12, 12],
        [15, 25, 11, 12, 11, 11, 15],
        [35, 12, 12, 12, 12, 17]
    ]
    goldRewards = [
        ["Origin Ball", "Rare Candy", "Bright Powder", "EXP Charm"],
        ["Origin Ball", "Bright Powder", "EXP Charm"]
    ]
    goldWeights = [
        [25, 50, 35, 15],
        [35, 50, 15]
    ]
    if print == "Silver":
        if brain in ["Noland", "Greta", "Tucker"]:
            index = 1
        elif brain in ["Lucy", "Spenser", "Brandon"]:
            index = 2
        elif brain == "Anabel":
            index = 3
        else:
            await interaction.response.send_message("Invalid Frontier Brain", ephemeral=True)
            return
        reward = random.choices(silverRewards[index], weights=silverRewardWeights[index], k=1)[0]
        await interaction.response.send_message(f"Battle Frontier Reward: {reward}")
        if db_player != -1:
            add_item(reward, 1, db_player)
    elif print == "Gold":
        if brain in ["Noland", "Greta", "Tucker", "Lucy", "Spenser", "Brandon"]:
            index = 1
        elif brain == "Anabel":
            index = 2
        else:
            await interaction.response.send_message("Invalid Frontier Brain", ephemeral=True)
            return
        reward = random.choices(goldRewards[index], weights=goldWeights[index], k=1)[0]
        await interaction.response.send_message(f"Battle Frontier Reward: {reward}")
        if db_player != -1:
            add_item(reward, 1, db_player)
    else:
        await interaction.response.send_message("Invalid Print", ephemeral=True)

@client.tree.command(name="mossdeep", description="Mossdeep City Meteor Ticket")
async def mossdeep(interaction: discord.Interaction, count: int = 1):
    outcomes = ["Minior (14 BP)", "Stardust x1", "Stardust x2", "Star Piece x1", "Stardust x3", "Star Piece x2", "Comet Shard x1", "Jirachi (19* BP)", "Diancie (18 BP)"]
    weights = [5, 1, 2, 2, 1.5, 1.5, 1, 0.8, 0.8]
    outcome = []
    for i in range(count):
        outcome.append(random.choices(outcomes, weights=weights, k=1)[0])
    outcome_str = "\n".join(outcome) if count > 1 else outcome[0]
    await interaction.response.send_message(f"Mossdeep City Meteor Ticket: {outcome_str}")

@client.tree.command(name="info", description="Reference images for game info")
async def info(interaction: discord.Interaction, type: Literal["Shop", "Frontier", "Events", "Items", "Heart Scale", "Bottle Cap", "BP Formula"]):
    checkDebug(interaction)
    if type == "Shop":
        await interaction.response.send_message("https://cdn.discordapp.com/attachments/1472884490530717707/1517044915035574403/IMG_4664.png?ex=6a34d9ad&is=6a33882d&hm=c32ede6124adde0c35d0d382450f9d0d47812ee452b261e4950ca62cf517407e&")
        await interaction.channel.send("https://cdn.discordapp.com/attachments/1472884490530717707/1517044915295485963/IMG_4665.png?ex=6a34d9ad&is=6a33882d&hm=2ac15c01f7719446924d6bd3a8695c98983966ef3075a89d5d8522af907109cd&")
    elif type == "Frontier":
        await interaction.response.send_message("https://cdn.discordapp.com/attachments/1472884490530717707/1517044915618578432/IMG_4666.png?ex=6a34d9ad&is=6a33882d&hm=33da1ae9404e4b966a23a9f792b28457db46494d90538db7f1abc09cf1478de1&")
    elif type == "Events":
        await interaction.response.send_message("https://cdn.discordapp.com/attachments/1472884490530717707/1517044915882692628/IMG_4667.png?ex=6a34d9ad&is=6a33882d&hm=af1c88d04c5c31af7d36d4edb20f65440bd0595aa91ea132b0108c65d0d85fda&")
        await interaction.channel.send("https://cdn.discordapp.com/attachments/1472884490530717707/1517044916193067058/IMG_4668.png?ex=6a34d9ad&is=6a33882d&hm=424b3358eded074a27640b39ec8d1021ba55ca375b7b290ac3c8864dc26f5646&")
    elif type == "Items":
        await interaction.response.send_message("https://cdn.discordapp.com/attachments/1472884490530717707/1517044916449050654/IMG_4669.png?ex=6a34d9ad&is=6a33882d&hm=732703740c954904e3a63ca47d5a7a598e5aa565cfece3465d1283eefae3c555&")
        await interaction.channel.send("https://cdn.discordapp.com/attachments/1472884490530717707/1517044917074002040/IMG_4671.png?ex=6a34d9ad&is=6a33882d&hm=5c3bed626ab372ac76ff017206e6d9ebc29cae5c30c4a19547a6e5c40749bbd7&")
    elif type == "Heart Scale":
        await interaction.response.send_message("https://cdn.discordapp.com/attachments/1472884490530717707/1517044917493567559/IMG_4672.png?ex=6a34d9ad&is=6a33882d&hm=ffdd11f4e0835a98a7690ca852ff6ea8c27ea0b38b2dbc2c67e09a9681789915&")
    elif type == "Bottle Cap":
        await interaction.response.send_message("https://cdn.discordapp.com/attachments/1472884490530717707/1517044917724250144/IMG_4673.png?ex=6a34d9ad&is=6a33882d&hm=051970bfc829cac6edf33e2e29cde0392764e7bbf45f6987e19fc01e0bbc4aa7&")
    else:
        await interaction.response.send_message("https://cdn.discordapp.com/attachments/1472884490530717707/1517044929614971020/IMG_4678.png?ex=6a34d9b0&is=6a338830&hm=e896752f8a08c15bfb9c815adb4a1da2bbefa7b2a6bfbbd0b4533a648283fdc9&")

@client.tree.command(name="see_encounters", description="See the possible encounters in a location")
async def see_encounters(interaction: discord.Interaction, location: Literal[*jsonNames1], route: Literal[*jsonNames2]):
    checkDebug(interaction)
    if location == "N/A" and route == "N/A":
        await interaction.response.send_message("You must specify a location or route.", ephemeral=True)
        return
    if location == "N/A":
        encounters = "\n".join(getJsonEntries(route))
        await interaction.response.send_message(f"Possible encounters in {route}: \n {encounters}")
    else:
        encounters = "\n".join(getJsonEntries(location))
        await interaction.response.send_message(f"Possible encounters in {location}: \n {encounters}")

@client.tree.command(name="diancie", description="Test the bot response")
async def diancie(interaction: discord.Interaction):
    checkDebug(interaction)
    await interaction.response.send_message("<:cafe_diancie_5:1474259182436880536>")

@client.tree.command(name="devecho", description="Sends a message (Dev)")
async def devecho(interaction: discord.Interaction, message: str):
    if interaction.user.id != 977110493057658921:
        await interaction.response.send_message("You are not the owner of this bot.", ephemeral=True)
        raise Exception("Not the owner.")
    await interaction.response.send_message("Sent!", ephemeral=True)
    await interaction.channel.send(message)
    
@client.tree.command(name="echo", description="Send a message")
@app_commands.checks.has_permissions(manage_messages=True)
async def echo(interaction: discord.Interaction, message: str):
    checkDebug(interaction)
    await interaction.response.send_message("Sent!", ephemeral=True)
    await interaction.channel.send(message)

@client.tree.command(name="test_type_effectiveness", description="Test the type effectiveness function")
async def test_type_effectiveness(interaction: discord.Interaction, attacker: Literal[*typeList], defender1: Literal[*typeList], defender2: Literal[*typeList] = "N/A"):
    checkDebug(interaction)
    if defender2 == "N/A":
        defender2 = ""
    interaction1 = PokemonTypeEffectiveness(attacker, 0, defender1)
    interaction2 = PokemonTypeEffectiveness(attacker, 0, defender2)
    interaction3 = typeEffectivenessConvert(interaction1[0], interaction2[0])
    await interaction.response.send_message(f'Attacker VS Defender 1: {interaction1}\nAttacker VS Defender 2: {interaction2}\nMultiplier: {interaction3}')
    
@client.tree.command(name="roll", description="Roll an RNG dice (e.g. 1d6 or 2d20)")
@app_commands.describe(dice="The dice to roll, like 1d6 or 2d20 (Default: 1d6)", reminder="Whether to give players a reminder for actions (Default: True)")
async def roll(interaction: discord.Interaction, dice: str = "1d6", reminder: bool = False):
    checkDebug(interaction)
    try:
        count, sides = map(int, dice.lower().split('d'))
        if count > 100:
            count = 100
        if sides > 1000:
            sides = 1000
        if count <= 0 or sides <= 0:
            raise ValueError
    except Exception:
        await interaction.response.send_message("Invalid dice format. Please use something like `1d6`.", ephemeral=True)
        return

    results = [random.randint(1, sides) for _ in range(count)]
    total = sum(results)
    
    await interaction.response.send_message(f'Rolled {dice}: {results} (Total: {total})')
    if reminder:
        await interaction.channel.send("""
        If you are rolling to move, answer the following questions:\n- Are you going to try to fly to another space? (Must be done before other actions)\n- Are you changing your Ace Pokemon?\n- Are you sailing to other places? (Slateport or Lilycove)\n- Are you checking the shop?\n- Are you using items such as Ultra Ball and Repel?\nAll answers will be assumed "No" if no respose is given.
        """)

@client.tree.command(name="bp_calc", description="Calculate BP of both sides")
@app_commands.describe(ally_bp="Base BP of Allied Pokemon", enemy_bp="Base BP of Enemy Pokemon", ally_pokemon="The name of Allied Pokemon", enemy_pokemon="The name of Enemy Pokemon", ally_alpha="Whether the Allied Pokemon is Alpha", enemy_alpha="Whether the Enemy Pokemon is Alpha", ally_item_bonus = "Item Bonus of Allied Pokemon (Default: None)", enemy_item_bonus = "Item Bonus of Enemy Pokemon (Default: None)", x_item = "Bonuses from X Items (Default: None)", weather = "Weather Bonus (Default: None)", inverse = "Whether it is Inverse Battle (Default: False)", white_flute = "Whether the White Flute is active (Default: False)")
@app_commands.choices(
    weather = battle1,
    ally_item_bonus = battle2,
    enemy_item_bonus = battle3,
    x_item = battle4
)
async def bp_calc1(interaction: discord.Interaction, ally_bp: int, enemy_bp: int, ally_alpha: bool, enemy_alpha: bool, ally_pokemon: str, enemy_pokemon: str, ally_item_bonus: app_commands.Choice[int] = 0, enemy_item_bonus: app_commands.Choice[int] = 0, x_item: app_commands.Choice[int] = 0, weather: app_commands.Choice[int] = 0, inverse: bool = False, white_flute: bool = False):
    await interaction.response.defer()
    await bp_calc(interaction, ally_bp, enemy_bp, ally_alpha, enemy_alpha, ally_pokemon, enemy_pokemon, ally_item_bonus, enemy_item_bonus, x_item, weather, inverse, white_flute)

@client.tree.command(name="auto_bp_calc", description="Calculate BP using database data")
@app_commands.choices(
    enemy_item_bonus = battle3,
    x_item = battle4
)
async def auto_bp_calc(interaction: discord.Interaction, ally_pokemon_id: int, enemy_bp: int, enemy_alpha: bool, enemy_pokemon: str, enemy_item_bonus: app_commands.Choice[int] = 0, x_item: app_commands.Choice[int] = 0, white_flute: bool = False):
    ally_pokemon = get_pokemon(ally_pokemon_id)
    await interaction.response.defer()
    if ally_pokemon[8] == "Choice Band":
        ally_item_bonus = 3
    elif ally_pokemon[8] == "Eviolite":
        ally_item_bonus = 5
    elif ally_pokemon[8] == "Weakness Policy":
        ally_item_bonus = -1
    elif ally_pokemon[8] == "Bright Powder":
        ally_item_bonus = -2
    elif ally_pokemon[8] == "Soul Dew":
        ally_item_bonus = 6
    else:
        ally_item_bonus = 0
    weather = get_current_turn()[2]
    if weather == "Drought":
        weather = 1
    elif weather == "Heavy Rain":
        weather = 2
    elif weather == "Desolate Land":
        weather = 3
    elif weather == "Primordial Sea":
        weather = 4
    elif weather == "Delta Stream":
        weather = 5
    else:
        weather = 0
    if get_current_turn()[1] == "Inverse Battle":
        inverse = True
    else:
        inverse = False
    await bp_calc(interaction, ally_pokemon[3] + ally_pokemon[4] + ally_pokemon[5], enemy_bp, ally_pokemon[7], enemy_alpha, ally_pokemon[1], enemy_pokemon, ally_item_bonus, enemy_item_bonus, x_item, weather, inverse, white_flute)

@client.tree.command(name="auto_combat", description="Simulate Pokemon Combat using database data")
@app_commands.describe(ally_pokemon_id="The ID of Allied Pokemon", enemy_bp="Base BP of Enemy Pokemon", enemy_pokemon="The name of Enemy Pokemon", enemy_alpha="Whether the Enemy Pokemon is Alpha", enemy_item_bonus = "Item Bonus of Enemy Pokemon (Default: None)", x_item = "Bonuses from X Items (Default: None)", white_flute = "Whether the White Flute is active (Default: False)")
@app_commands.choices(
    enemy_item_bonus = battle3,
    x_item = battle4
)
async def auto_combat(interaction: discord.Interaction, ally_pokemon_id: int, enemy_bp: int, enemy_alpha: bool, enemy_pokemon: str, enemy_item_bonus: app_commands.Choice[int] = 0, x_item: app_commands.Choice[int] = 0, white_flute: bool = False):
    ally_pokemon = get_pokemon(ally_pokemon_id)
    await interaction.response.defer()
    if ally_pokemon[8] == "Choice Band":
        ally_item_bonus = 3
    elif ally_pokemon[8] == "Eviolite":
        ally_item_bonus = 5
    elif ally_pokemon[8] == "Weakness Policy":
        ally_item_bonus = -1
    elif ally_pokemon[8] == "Bright Powder":
        ally_item_bonus = -2
    elif ally_pokemon[8] == "Soul Dew":
        ally_item_bonus = 6
    else:
        ally_item_bonus = 0
    weather = get_current_turn()[2]
    if weather == "Drought":
        weather = 1
    elif weather == "Heavy Rain":
        weather = 2
    elif weather == "Desolate Land":
        weather = 3
    elif weather == "Primordial Sea":
        weather = 4
    elif weather == "Delta Stream":
        weather = 5
    else:
        weather = 0
    if get_current_turn()[1] == "Inverse Battle":
        inverse = True
    else:
        inverse = False
    allyBP, enemyBP, leagueBP = await bp_calc(interaction, ally_pokemon[3] + ally_pokemon[4] + ally_pokemon[5], enemy_bp, ally_pokemon[7], enemy_alpha, ally_pokemon[1], enemy_pokemon, ally_item_bonus, enemy_item_bonus, x_item, weather, inverse, white_flute)
    combatResult = random.randint(1, allyBP + enemyBP)
    if combatResult <= allyBP:
        await interaction.followup.send("Allied Pokemon won!")
        expGain = 1
        if get_current_turn()[1] == "EXP Power":
            expGain += 1
        if check_item(ally_pokemon[2], "EXP Charm"):
            expGain += 1
        if check_item(ally_pokemon[2], "EXP Share"):
            for pokemon in get_player_party(ally_pokemon[2]):
                if pokemon[0] != ally_pokemon_id and not pokemon[9]:
                    add_exp(pokemon[0], (expGain + 1) if pokemon[8] == "Lucky Egg" else expGain)
            await interaction.followup.send(f"The party gained {expGain} EXP thanks to EXP Share!")
        if ally_pokemon[8] == "Lucky Egg":
            expGain += 1
        add_exp(ally_pokemon_id, expGain)
        if ally_pokemon[5] + expGain >= get_level_cap(ally_pokemon):
            await interaction.followup.send(f"Pokemon {ally_pokemon_id} has reached the level cap!")
            add_exp(ally_pokemon_id, get_level_cap(ally_pokemon) - ally_pokemon[5] - expGain)
        else:
            await interaction.followup.send(f"Pokemon {ally_pokemon_id} gained {expGain} EXP!")
        return True
    else:
        await interaction.followup.send("Enemy Pokemon won!")
        faint_pokemon(ally_pokemon_id)
        await interaction.followup.send(f"Pokemon {ally_pokemon_id} fainted!")
        return False

@client.tree.command(name="combat", description="Simulate Pokemon Combat")
@app_commands.describe(ally_bp="Base BP of Allied Pokemon", enemy_bp="Base BP of Enemy Pokemon", ally_pokemon="The name of Allied Pokemon", enemy_pokemon="The name of Enemy Pokemon", ally_alpha="Whether the Allied Pokemon is Alpha", enemy_alpha="Whether the Enemy Pokemon is Alpha", ally_item_bonus = "Item Bonus of Allied Pokemon (Default: None)", enemy_item_bonus = "Item Bonus of Enemy Pokemon (Default: None)", x_item = "Bonuses from X Items (Default: None)", weather = "Weather Bonus (Default: None)", inverse = "Whether it is Inverse Battle (Default: False)", white_flute = "Whether the White Flute is active (Default: False)")
@app_commands.choices(
    weather = [
        app_commands.Choice(name="Drought", value=1),
        app_commands.Choice(name="Heavy Rain", value=2),
        app_commands.Choice(name="Desolate Land", value=3),
        app_commands.Choice(name="Primordial Sea", value=4),
        app_commands.Choice(name="Delta Stream", value=5)
    ],
    ally_item_bonus = [
        app_commands.Choice(name="None", value=0),
        app_commands.Choice(name="Choice Band (+3 BP)", value=3),
        app_commands.Choice(name="Eviolite (+5 BP)", value=5),
        app_commands.Choice(name="Weakness Policy (x2 BP)", value=-1),
        app_commands.Choice(name="Bright Powder (-2 Enemy BP)", value=-2),
        app_commands.Choice(name="Soul Dew (+6 BP)", value=6)
    ],
    enemy_item_bonus = [
        app_commands.Choice(name="None", value=0),
        app_commands.Choice(name="Choice Band (+3 BP)", value=3),
        app_commands.Choice(name="Eviolite (+5 BP)", value=5),
        app_commands.Choice(name="Weakness Policy (x2 BP)", value=-1),
        app_commands.Choice(name="Bright Powder (-2 Enemy BP)", value=-2),
        app_commands.Choice(name="Soul Dew (+6 BP)", value=6)
    ],
    x_item = [
        app_commands.Choice(name="None", value=0),
        app_commands.Choice(name="X Attack (+2 BP)", value=2),
        app_commands.Choice(name="X Defense (-2 Enemy BP)", value=-2)
    ]
)
async def combat(interaction: discord.Interaction, ally_bp: int, enemy_bp: int, ally_alpha: bool, enemy_alpha: bool, ally_pokemon: str, enemy_pokemon: str, ally_item_bonus: app_commands.Choice[int] = 0, enemy_item_bonus: app_commands.Choice[int] = 0, x_item: app_commands.Choice[int] = 0, weather: app_commands.Choice[int] = 0, inverse: bool = False, white_flute: bool = False):
    await interaction.response.defer()
    allyBP, enemyBP, leagueBP = await bp_calc(interaction, ally_bp, enemy_bp, ally_alpha, enemy_alpha, ally_pokemon, enemy_pokemon, ally_item_bonus, enemy_item_bonus, x_item, weather, inverse, white_flute)
    combatResult = random.randint(1, allyBP + enemyBP)
    if combatResult <= allyBP:
        await interaction.followup.send("Allied Pokemon won!")
        return True
    else:
        await interaction.followup.send("Enemy Pokemon won!")
        return False

"""
@client.tree.command(name="league", description="Calculate League Battles")
@app_commands.describe(ally_bp="Base BP of Allied Pokemon", ally_pokemon="The name of Allied Pokemon", enemy_pokemon="The name of Enemy Pokemon", ally_alpha="Whether the Allied Pokemon is Alpha", ally_item_bonus = "Item Bonus of Allied Pokemon (Default: None)", x_item = "Bonuses from X Items (Default: None)", weather = "Weather Bonus (Default: None)", inverse = "Whether it is Inverse Battle (Default: False)", white_flute = "Whether the White Flute is active (Default: False)", league = "League Battle Member")
@app_commands.choices(
    weather = [
        app_commands.Choice(name="Drought", value=1),
        app_commands.Choice(name="Heavy Rain", value=2),
        app_commands.Choice(name="Desolate Land", value=3),
        app_commands.Choice(name="Primordial Sea", value=4),
        app_commands.Choice(name="Delta Stream", value=5)
    ],
    ally_item_bonus = [
        app_commands.Choice(name="None", value=0),
        app_commands.Choice(name="Choice Band (+3 BP)", value=3),
        app_commands.Choice(name="Eviolite (+5 BP)", value=5),
        app_commands.Choice(name="Weakness Policy (x2 BP)", value=-1),
        app_commands.Choice(name="Bright Powder (-2 Enemy BP)", value=-2),
        app_commands.Choice(name="Soul Dew (+6 BP)", value=6)
    ],
    x_item = [
        app_commands.Choice(name="None", value=0),
        app_commands.Choice(name="X Attack (+2 BP)", value=2),
        app_commands.Choice(name="X Defense (-2 Enemy BP)", value=-2)
    ]
)
async def league(interaction: discord.Interaction, ally_bp:  ally_alpha: bool, ally_pokemon: str, enemy_pokemon: str, league: str, ally_item_bonus: app_commands.Choice[int] = 0, x_item: app_commands.Choice[int] = 0, weather: app_commands.Choice[int] = 0, inverse: bool = False, white_flute: bool = False):
    await interaction.response.defer()
    enemyAlpha = False
    enemy_bp, enemy_hp, enemy_pokemon = 0, 0, ""
    if league == "Sidney":
        enemy_bp = 29
        enemy_hp = 50
        enemy_pokemon = "Absol"
    elif league == "Phoebe":
        enemy_bp = 26
        enemy_hp = 70
        enemy_pokemon = "Sableye"
    elif league == "Glacia":
        enemy_bp = 27
        enemy_hp = 75
        enemy_pokemon = "Glalie"
    elif league == "Drake":
        enemy_bp = 28
        enemy_hp = 80
        enemy_pokemon = "Salamence"
    elif league == "Steven":
        enemy_bp = 29
        enemy_hp = 70
        enemy_pokemon = "Aerodactyl"
    else:
        await interaction.followup.send("Invalid League Member", ephemeral=True)
        return
    battleStatus = 0 # 1 = win, 2 = lose
    while battleStatus == 0:
"""

@client.tree.command(name="auto_gym", description="Simulate a gym battle using database data")
@app_commands.describe(ally_pokemon_id="The ID of Allied Pokemon", gym = "Gym Leader", x_item = "Bonuses from X Items (Default: None)", white_flute = "Whether the White Flute is active (Default: False)")
@app_commands.choices(
    x_item = battle4
)
async def auto_gym(interaction: discord.Interaction, ally_pokemon_id: int, gym: Literal["Roxanne", "Brawly", "Wattson", "Flannery", "Norman", "Winona", "Tate & Liza", "Wallace"], x_item: app_commands.Choice[int] = 0, white_flute: bool = False, ally_pokemon_2_id: int = -1):
    data = readEnemyJson("gym", gym)
    enemy_bp = data["bp"]
    enemy_pokemon = data["pokemon"]
    enemy_alpha = True if "alpha" in data else False
    enemy_item_bonus = data["item_bonus"] if "item_bonus" in data else 0
    ally_pokemon = get_pokemon(ally_pokemon_id)
    if ally_pokemon_2_id != -1:
        ally_pokemon_2 = get_pokemon(ally_pokemon_2_id)
    await interaction.response.defer()
    if ally_pokemon[8] == "Choice Band":
        ally_item_bonus = 3
    elif ally_pokemon[8] == "Eviolite":
        ally_item_bonus = 5
    elif ally_pokemon[8] == "Weakness Policy":
        ally_item_bonus = -1
    elif ally_pokemon[8] == "Bright Powder":
        ally_item_bonus = -2
    elif ally_pokemon[8] == "Soul Dew":
        ally_item_bonus = 6
    else:
        ally_item_bonus = 0
    if ally_pokemon_2_id != -1:
        if ally_pokemon_2[8] == "Choice Band":
            ally_item_bonus_2 = 3
        elif ally_pokemon_2[8] == "Eviolite":
            ally_item_bonus_2 = 5
        elif ally_pokemon_2[8] == "Weakness Policy":
            ally_item_bonus_2 = -1
        elif ally_pokemon_2[8] == "Bright Powder":
            ally_item_bonus_2 = -2
        elif ally_pokemon_2[8] == "Soul Dew":
            ally_item_bonus_2 = 6
        else:
            ally_item_bonus_2 = 0
    weather = get_current_turn()[2]
    if weather == "Drought":
        weather = 1
    elif weather == "Heavy Rain":
        weather = 2
    elif weather == "Desolate Land":
        weather = 3
    elif weather == "Primordial Sea":
        weather = 4
    elif weather == "Delta Stream":
        weather = 5
    else:
        weather = 0
    if get_current_turn()[1] == "Inverse Battle":
        inverse = True
    else:
        inverse = False
    allyFainted = 0
    enemyFainted = 0
    allyBP, enemyBP, leagueBP = await bp_calc(interaction, ally_pokemon[3] + ally_pokemon[4] + ally_pokemon[5], enemy_bp, ally_pokemon[7], enemy_alpha, ally_pokemon[1], enemy_pokemon, ally_item_bonus, enemy_item_bonus, x_item, weather, inverse, white_flute)
    if ally_pokemon_2_id != -1:
        allyBP2, enemyBP2, leagueBP2 = await bp_calc(interaction, ally_pokemon_2[3] + ally_pokemon_2[4] + ally_pokemon_2[5], enemy_bp, ally_pokemon_2[7], enemy_alpha, ally_pokemon_2[1], enemy_pokemon, ally_item_bonus_2, enemy_item_bonus, x_item, weather, inverse, white_flute)
    combatResult = random.randint(1, allyBP + enemyBP)
    if combatResult <= allyBP:
        await interaction.followup.send("Allied Pokemon won!")
        expGain = 1
        if check_item(ally_pokemon[2], "EXP Charm"):
            expGain += 1
        if check_item(ally_pokemon[2], "EXP Share"):
            for pokemon in get_player_party(ally_pokemon[2]):
                if pokemon[0] != ally_pokemon_id and not pokemon[9]:
                    add_exp(pokemon[0], (expGain + 1) if pokemon[8] == "Lucky Egg" else expGain)
            await interaction.followup.send(f"The party gained {expGain} EXP thanks to EXP Share!")
        if ally_pokemon[8] == "Lucky Egg":
            expGain += 1
        add_exp(ally_pokemon_id, expGain)
        if ally_pokemon[5] + expGain >= get_level_cap(ally_pokemon):
            await interaction.followup.send(f"Pokemon {ally_pokemon_id} has reached the level cap!")
            add_exp(ally_pokemon_id, get_level_cap(ally_pokemon) - ally_pokemon[5] - expGain)
        else:
            await interaction.followup.send(f"Pokemon {ally_pokemon_id} gained {expGain} EXP!")
        enemyFainted += 1
    else:
        await interaction.followup.send("Enemy Pokemon won!")
        faint_pokemon(ally_pokemon_id)
        await interaction.followup.send(f"Pokemon {ally_pokemon_id} fainted!")
        allyFainted += 1
    if ally_pokemon_2_id != -1:
        while max(allyFainted, enemyFainted) < 2:
            tempAllyBP = allyBP if allyFainted == 0 else allyBP2
            tempEnemyBP = enemyBP if enemyFainted == 0 else enemyBP2
            combatResult = random.randint(1, tempAllyBP + tempEnemyBP)
            if combatResult <= tempAllyBP:
                await interaction.followup.send("Allied Pokemon won!")
                expGain = 1
                if get_current_turn()[1] == "EXP Power":
                    expGain += 1
                if check_item(ally_pokemon[2], "EXP Charm"):
                    expGain += 1
                if check_item(ally_pokemon[2], "EXP Share"):
                    for pokemon in get_player_party(ally_pokemon[2]):
                        if pokemon[0] != ally_pokemon_id and not pokemon[9]:
                            add_exp(pokemon[0], (expGain + 1) if pokemon[8] == "Lucky Egg" else expGain)
                    await interaction.followup.send(f"The party gained {expGain} EXP thanks to EXP Share!")
                if ally_pokemon[8] == "Lucky Egg":
                    expGain += 1
                add_exp(ally_pokemon_id, expGain)
                if ally_pokemon[5] >= get_level_cap(ally_pokemon):
                    await interaction.followup.send(f"Pokemon {ally_pokemon_id} has reached the level cap!")
                    add_exp(ally_pokemon_id, ally_pokemon[5] - get_level_cap(ally_pokemon))
                await interaction.followup.send(f"Pokemon {ally_pokemon_id} gained {expGain} EXP!")
                enemyFainted += 1
            else:
                await interaction.followup.send("Enemy Pokemon won!")
                faint_pokemon(ally_pokemon_id if allyFainted == 0 else ally_pokemon_2_id)
                await interaction.followup.send(f"Pokemon {ally_pokemon_id if allyFainted == 0 else ally_pokemon_2_id} fainted!")
                allyFainted += 1
        if allyFainted == 2:
            await interaction.followup.send("Enemy won the battle!")
        else:
            await interaction.followup.send("Player won the battle!")

@client.tree.command(name="gym", description="Simulate a gym battle")
@app_commands.describe(ally_bp="Base BP of Allied Pokemon", ally_pokemon="The name of Allied Pokemon", ally_alpha="Whether the Allied Pokemon is Alpha", ally_item_bonus = "Item Bonus of Allied Pokemon (Default: None)", x_item = "Bonuses from X Items (Default: None)", weather = "Weather Bonus (Default: None)", inverse = "Whether it is Inverse Battle (Default: False)", white_flute = "Whether the White Flute is active (Default: False)", gym = "Gym Leader")
@app_commands.choices(
    weather = battle1,
    ally_item_bonus = battle2,
    ally_item_bonus_2 = battle2,
    x_item = battle4
)
async def gym(interaction: discord.Interaction, ally_bp: int, ally_alpha: bool, ally_pokemon: str, gym: Literal["Roxanne", "Brawly", "Wattson", "Flannery", "Norman", "Winona", "Tate & Liza", "Wallace"], ally_item_bonus: app_commands.Choice[int] = 0, x_item: app_commands.Choice[int] = 0, weather: app_commands.Choice[int] = 0, inverse: bool = False, white_flute: bool = False, ally_bp_2: int = 0, ally_alpha_2: bool = False, ally_pokemon_2: str = "", ally_item_bonus_2: app_commands.Choice[int] = 0):
    data = readEnemyJson("gym", gym)
    enemy_bp = data["bp"]
    enemy_pokemon = data["pokemon"]
    enemy_alpha = True if "alpha" in data else False
    enemy_item_bonus = data["item_bonus"] if "item_bonus" in data else 0
    allyFainted = 0
    enemyFainted = 0
    await interaction.response.defer()
    allyBP, enemyBP, leagueBP = await bp_calc(interaction, ally_bp, enemy_bp, ally_alpha, enemy_alpha, ally_pokemon, enemy_pokemon, ally_item_bonus, enemy_item_bonus, x_item, weather, inverse, white_flute)
    if ally_pokemon_2 != "":
        allyBP2, enemyBP2, leagueBP2 = await bp_calc(interaction, ally_bp_2, enemy_bp, ally_alpha_2, enemy_alpha, ally_pokemon_2, enemy_pokemon, ally_item_bonus_2, enemy_item_bonus, x_item, weather, inverse, white_flute)
    combatResult = random.randint(1, allyBP + enemyBP)
    if combatResult <= allyBP:
        await interaction.followup.send("Allied Pokemon won!")
        enemyFainted += 1
    else:
        await interaction.followup.send("Enemy Pokemon won!")
        allyFainted += 1
    if ally_pokemon_2 != "":
        while max(allyFainted, enemyFainted) < 2:
            tempAllyBP = allyBP if allyFainted == 0 else allyBP2
            tempEnemyBP = enemyBP if enemyFainted == 0 else enemyBP2
            combatResult = random.randint(1, tempAllyBP + tempEnemyBP)
            if combatResult <= tempAllyBP:
                await interaction.followup.send("Allied Pokemon won!")
                enemyFainted += 1
            else:
                await interaction.followup.send("Enemy Pokemon won!")
                allyFainted += 1
        if allyFainted == 2:
            await interaction.followup.send("Enemy won the battle!")
        else:
            await interaction.followup.send("Player won the battle!")

@client.tree.command(name="turn", description="Change the turn count")
async def turn(interaction: discord.Interaction):
    checkDebug(interaction)
    """"
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT * FROM turn")
                turn = cur.fetchone()
                if not turn:
                    cur.execute("INSERT INTO turn (turn) VALUES (0)")
                    conn.commit()
                    turn = {"turn": 0}
                if type == "add":
                    turn["turn"] += value
                elif type == "set":
                    turn["turn"] = value
                elif type == "reset":
                    turn["turn"] = 0
                cur.execute("UPDATE turn SET turn = %s", (turn["turn"],))
                conn.commit()
                await interaction.response.send_message(f"Turn count is now {turn['turn']}")
    except Exception as e:
        print(f"DB Error: {e}")
        await interaction.response.send_message("An error occurred while fetching the data.", ephemeral=True)
    """
    # global turnCount
    # elif type == "query":
        # await interaction.response.send_message(f"Turn count is {turnCount}")
    try:
        turnCount = get_current_turn()[0]
    except TypeError:
        turnCount = 0

    turnCount += 1
    await interaction.response.send_message(f"Turn count is now {turnCount}")
    await asyncio.sleep(3)
    regularEvents = {
        "Item Spawn": 4,
        "Item Spawn EX": 5,
        "Egg Spawn": 9,
        "Big Dice": 13,
        "Sparkling Power 1": 14,
        "Sparkling Power 2": 15,
        "Sparkling Power 3": 16,
        "Alpha Power 1": 17,
        "Alpha Power 2": 18,
        "Alpha Power 3": 19,
        "Item Power": 21,
        "EXP Power": 23,
        "Stat Holiday": 26,
        "Inverse Battle": 29,
        "Double Battles": 30,
        "Overworked": 31,
        "Choose Your Fate": 32
    }
    regularEventRandom = random.randint(1, 32)
    for event in regularEvents:
        if regularEventRandom <= regularEvents[event]:
            regularEventChosen = event
            break
    
    while regularEventChosen in (last_three_events() if last_three_events() else []):
        regularEventRandom = random.randint(1, 32)
        regularEventChosen = ""
        for event in regularEvents:
            if regularEventRandom <= regularEvents[event]:
                regularEventChosen = event
                break
    await interaction.followup.send(f"Event: {regularEventChosen}")
    await asyncio.sleep(1)
    if (turnCount - 1) % 3 == 0:
        await interaction.followup.send("The sky seems to be changing...")
        await asyncio.sleep(5)
        weatherList = {
            "Clear": 4,
            "Drought": 5,
            "Heavy Rain": 6,
            "Meteor": 7,
            "Desolate Land": 8,
            "Primordial Sea": 9,
            "Delta Stream": 10,
            "Mirage Island": 11,
            "Spacetime Rift": 12
        }
        weatherRandom = random.randint(1, 12)
        weatherChosen = ""
        for weather in weatherList:
            if weatherRandom <= weatherList[weather]:
                weatherChosen = weather
                break
        await interaction.followup.send(f"Weather: {weatherChosen} (3 turns)")
    else:
        weatherChosen = get_current_turn()[2]
    specialEventChance = random.randint(1, 100)
    if specialEventChance <= 20:
        await interaction.followup.send("Something seems off...")
        await asyncio.sleep(5)
        specialEventChosen = random.choice(['Mass Outbreak', 'Massive Mass Outbreak', 'Lunar Blessing', 'Lunar Eclipse', 'Shadow Team', 'Spinning Spinda', 'Contest Spectacular', 'Choose Your Fate'])
        await interaction.followup.send(f"Special Event: {specialEventChosen}") # Trade Time removed
    freeFlight = random.randint(1, 10)
    if freeFlight >= 9:
        await interaction.followup.send("Free Flight! ALL players may move to one city of their choice.")
    add_turn(regularEventChosen, weatherChosen, (specialEventChosen if specialEventChance <= 20 else None))
        
@client.tree.command(name="shalpha_roll", description="Perform one roll for Shiny and Alpha attributes")
@app_commands.describe(shiny_charm="Whether the Shiny Charm is active (Default: False)", glimmering_charm="Whether the Glimmering Charm is active (Default: False)", sparkling_power="Sparkling Power level (0-3) (Default: 0)", alpha_power="Alpha Power level (0-3) (Default: 0)")
async def shalpha_roll(interaction: discord.Interaction, shiny_charm: bool = False, glimmering_charm: bool = False, sparkling_power: int = 0, alpha_power: int = 0):
    checkDebug(interaction)
    # Validate inputs
    await shiny_alpha_roll(interaction, shiny_charm=shiny_charm, glimmering_charm=glimmering_charm, sparkling_power=sparkling_power, alpha_power=alpha_power)

@client.tree.command(name="help", description="A guide to using the bot")
async def help(interaction: discord.Interaction):
    checkDebug(interaction)
    embed = discord.Embed(title="How to use The Cooler Diancie",
                          description="This is a bot that mainly helps with the hosting of the Pokemon Board Game. It automates most features to reduce game time drastically, and to reduce manual error. \nUsually, this bot is only used by the host. If you wish to try out the bot yourself, or are planning to host a game with other friends, then please read this to the end.\n\n**Pokemon Board Game**\n**`/roll`**\nThe very basic command. Used to roll a set of dice. Enter your input in the format of `2d6` (2 six-sided dice). Defaults to `1d6`.\n\n**`/turn`**\nUsed to change the turn counter and activate events. Default is 20% chance for Special Events.\n\n**`/bp_calc`**\nUsed to calculate the BP of both sides in a battle. This command is complicated, so please make sure you have experience with it.\n\n**`/combat`**\nSimulates a Pokemon Battle. Automatically calculates BP.\n\n**`/gym`**\nSimulates a gym battle.\n\n**`/encounter`**\nUsed to roll encounter different pokemon on White spaces. Automatically rolls for shinies and alphas. Enter either `location` or `route` only, and set the other to `N/A`. Beware that it floods chat if the `count` is large.\n\n**`/item`**\nUsed to roll for items on Blue spaces. \n\n**`/secret`**\nUsed to roll for secret location loot. \n\n**`/itemspawn`**\nUsed to roll for items in Item Spawns.\n\n**`/location`**\nUsed to roll for a random location.\n\n**`/frontier_silver`**\nRolls the leader and pokemon of Silver Print Battle Frontier.\n\n**`/frontier_gold`**\nRolls the pokemon of Gold Print Battle Frontier.\n\n**`/frontier_rewards`**\nRolls the rewards of Battle Frontier.\n\n**`/mossdeep`**\nRolls the Mossdeep City Meteor Ticket.\n\n**`/shalpha_roll`**\nUsed to manually roll shiny-alpha chances.\n\n**`/test_type_effectiveness`**\nUsed to test the type effectiveness calculation of the bot.\n\n**`/gamerules`**\nUsed to display a quick reference of game rules.\n\n**Misc**\n**`/debug`**\nUsed to toggle debug mode. (WIP) (Owner only)\n\n**`/devecho`**\nUsed to send a custom message as the bot. (Owner only)\n\n**`/echo`**\nUsed to send a custom message as the bot. (Must have `Manage Messages` permissions)\n\n**`/diancie`**\nUsed to test the bot response.\n\n**`/help`**\nShows this message.",
                          colour=0xffa4ff,
                          #timestamp=datetime.now()
                         )

    embed.set_author(name="The Cooler Diancie")
    await interaction.response.send_message(embed=embed)

"""
@client.tree.command(name="check_pokedollars", description="Get the value of a subject")
@app_commands.describe(subject_name="The name of the subject (Subject 1, Subject 2, Subject 3)")
async def get_subject(interaction: discord.Interaction, subject_name: str):
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT * FROM subjects WHERE name = %s", (subject_name,))
                subject = cur.fetchone()
                
                if subject:
                    await interaction.response.send_message(f'The value for **{subject["name"]}** is: `{subject["value"]}`')
                else:
                    await interaction.response.send_message(f'Player **{subject_name}** not found.', ephemeral=True)
    except Exception as e:
        print(f"DB Error: {e}")
        await interaction.response.send_message("An error occurred while fetching the data.", ephemeral=True)

@client.tree.command(name="set_pokedollars", description="Set the value of a subject")
@app_commands.describe(subject_name="The name of the player", new_value="The new balance to set")
async def set_subject(interaction: discord.Interaction, subject_name: str, new_value: str):
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                # Check if subject exists
                cur.execute("SELECT id FROM subjects WHERE name = %s", (subject_name,))
                subject = cur.fetchone()
                
                if subject:
                    cur.execute("UPDATE subjects SET value = %s WHERE id = %s", (new_value, subject["id"]))
                    conn.commit()
                    await interaction.response.send_message(f"Successfully updated **{subject_name}**'s balance to `{new_value}`.")
                else:
                    await interaction.response.send_message(f'Subject **{subject_name}** not found.', ephemeral=True)
    except Exception as e:
        print(f"DB Error: {e}")
        await interaction.response.send_message("An error occurred while updating the data.", ephemeral=True)
"""

if __name__ == '__main__':
    token = os.environ.get('DISCORD_TOKEN')
    if not token:
        print("DISCORD_TOKEN environment variable not set. Please set it in Replit Secrets.")
    else:
        client.run(token)
