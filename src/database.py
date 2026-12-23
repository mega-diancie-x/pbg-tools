import sqlite3
import os
import json

def init_db():
    conn = sqlite3.connect("src/game.db")
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS turn(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event TEXT NOT NULL,
            weather TEXT NOT NULL,
            special_event TEXT
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS player(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            pokedollars INTEGER NOT NULL,
            mega_energy INTEGER NOT NULL
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS pokemon(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            player_id INTEGER NOT NULL,
            bst INTEGER NOT NULL,
            rare INTEGER NOT NULL,
            exp INTEGER NOT NULL,
            shiny BOOLEAN NOT NULL,
            alpha BOOLEAN NOT NULL,
            held_item TEXT NOT NULL,
            fainted BOOLEAN NOT NULL,
            party BOOLEAN NOT NULL,
            FOREIGN KEY (player_id) REFERENCES player(id)
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS items(
            entry_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            player_id INTEGER NOT NULL,
            FOREIGN KEY (player_id) REFERENCES player(id)
        )
    """)
    conn.commit()
    conn.close()
    print("Database initialized")

def reset_game():
    conn  = sqlite3.connect("src/game.db")
    c = conn.cursor()
    c.execute("DROP TABLE turn")
    c.execute("DROP TABLE player")
    c.execute("DROP TABLE pokemon")
    c.execute("DROP TABLE items")
    conn.commit()
    conn.close()

def add_turn(event, weather, special_event = None):
    conn = sqlite3.connect("src/game.db")
    c = conn.cursor()
    c.execute("INSERT INTO turn (event, weather, special_event) VALUES (?, ?, ?)", (event, weather, special_event))
    conn.commit()
    conn.close()

def update_turn(turn_id, event = None, weather = None, special_event = None):
    conn = sqlite3.connect("src/game.db")
    c = conn.cursor()
    if event:
        c.execute("UPDATE turn SET event = ? WHERE id = ?", (event, turn_id))
    if weather:
        c.execute("UPDATE turn SET weather = ? WHERE id = ?", (weather, turn_id))
    if special_event:
        c.execute("UPDATE turn SET special_event = ? WHERE id = ?", (special_event, turn_id))
    conn.commit()
    conn.close()

def get_current_turn():
    conn = sqlite3.connect("src/game.db")
    c = conn.cursor()
    c.execute("SELECT * FROM turn ORDER BY id DESC LIMIT 1")
    turn = c.fetchone()
    conn.close()
    return turn
    
def get_turns():
    conn = sqlite3.connect("src/game.db")
    c = conn.cursor()
    c.execute("SELECT * FROM turn")
    turns = c.fetchall()
    conn.close()
    return turns

def last_three_events():
    conn = sqlite3.connect("src/game.db")
    c = conn.cursor()
    c.execute("SELECT event FROM turn ORDER BY id DESC LIMIT 3")
    events = c.fetchall()
    conn.close()
    return events

def add_player(name, pokedollars = 300, mega_energy = 3):
    conn = sqlite3.connect("src/game.db")
    c = conn.cursor()
    c.execute("INSERT INTO player (name, pokedollars, mega_energy) VALUES (?, ?, ?)", (name, pokedollars, mega_energy))
    conn.commit()
    conn.close()

def update_player(player_id, name = None, pokedollars = None, mega_energy = None):
    conn = sqlite3.connect("src/game.db")
    c = conn.cursor()
    if name:
        c.execute("UPDATE player SET name = ? WHERE id = ?", (name, player_id))
    if pokedollars:
        c.execute("UPDATE player SET pokedollars = ? WHERE id = ?", (pokedollars, player_id))
    conn.commit()
    conn.close()

def add_balance(player_id, amount):
    conn = sqlite3.connect("src/game.db")
    c = conn.cursor()
    c.execute("UPDATE player SET pokedollars = pokedollars + ? WHERE id = ?", (amount, player_id))
    conn.commit()
    conn.close()
    
def get_balance(player_id):
    conn = sqlite3.connect("src/game.db")
    c = conn.cursor()
    c.execute("SELECT pokedollars FROM player WHERE id = ?", (player_id,))
    balance = c.fetchone()
    conn.close()
    return balance

def add_mega_energy(player_id, amount = 1):
    conn = sqlite3.connect("src/game.db")
    c = conn.cursor()
    c.execute("UPDATE player SET mega_energy = mega_energy + ? WHERE id = ?", (amount, player_id))
    conn.commit()
    conn.close()

def get_mega_energy(player_id):
    conn = sqlite3.connect("src/game.db")
    c = conn.cursor()
    c.execute("SELECT mega_energy FROM player WHERE id = ?", (player_id,))
    mega_energy = c.fetchone()
    conn.close()
    return mega_energy

def get_player(player_id):
    conn = sqlite3.connect("src/game.db")
    c = conn.cursor()
    c.execute("SELECT * FROM player WHERE id = ?", (player_id,))
    player = c.fetchone()
    conn.close()
    return player

def get_players():
    conn = sqlite3.connect("src/game.db")
    c = conn.cursor()
    c.execute("SELECT * FROM player")
    players = c.fetchall()
    conn.close()
    return players

def add_pokemon(name, player_id, bst, rare = 0, exp = 0, shiny = False, alpha = False, held_item = "None", fainted = False, party = True):
    conn = sqlite3.connect("src/game.db")
    c = conn.cursor()
    c.execute("INSERT INTO pokemon (name, player_id, bst, rare, exp, shiny, alpha, held_item, fainted, party) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (name, player_id, bst, rare, exp, shiny, alpha, held_item, fainted, party))
    conn.commit()
    conn.close()

def update_pokemon(pokemon_id, name = None, player_id = None, bst = None, rare = None, exp = None, shiny = None, alpha = None, held_item = None):
    conn = sqlite3.connect("src/game.db")
    c = conn.cursor()
    if name:
        c.execute("UPDATE pokemon SET name = ? WHERE id = ?", (name, pokemon_id))
    if player_id:
        c.execute("UPDATE pokemon SET player_id = ? WHERE id = ?", (player_id, pokemon_id))
    if bst:
        c.execute("UPDATE pokemon SET bst = ? WHERE id = ?", (bst, pokemon_id))
    if rare:
        c.execute("UPDATE pokemon SET rare = ? WHERE id = ?", (rare, pokemon_id))
    if exp:
        c.execute("UPDATE pokemon SET exp = ? WHERE id = ?", (exp, pokemon_id))
    if shiny:
        c.execute("UPDATE pokemon SET shiny = ? WHERE id = ?", (shiny, pokemon_id))
    if alpha:
        c.execute("UPDATE pokemon SET alpha = ? WHERE id = ?", (alpha, pokemon_id))
    if held_item:
        c.execute("UPDATE pokemon SET held_item = ? WHERE id = ?", (held_item, pokemon_id))
    conn.commit()
    conn.close()

def release_pokemon(pokemon_id):
    conn = sqlite3.connect("src/game.db")
    c = conn.cursor()
    c.execute("DELETE FROM pokemon WHERE id = ?", (pokemon_id,))
    conn.commit()
    conn.close()

def faint_pokemon(pokemon_id):
    conn = sqlite3.connect("src/game.db")
    c = conn.cursor()
    c.execute("UPDATE pokemon SET fainted = True WHERE id = ?", (pokemon_id,))
    conn.commit()
    conn.close()

def revive_pokemon(pokemon_id):
    conn = sqlite3.connect("src/game.db")
    c = conn.cursor()
    c.execute("UPDATE pokemon SET fainted = False WHERE id = ?", (pokemon_id,))
    conn.commit()
    conn.close()

def add_extra_bp(pokemon_id, rare = 3):
    conn = sqlite3.connect("src/game.db")
    c = conn.cursor()
    c.execute("UPDATE pokemon SET rare = ? WHERE id = ?", (rare, pokemon_id))
    conn.commit()
    conn.close()

def add_item(name, quantity, player_id):
    conn =  sqlite3.connect("src/game.db")
    c = conn.cursor()
    c.execute("SELECT * FROM items WHERE name = ? AND player_id = ?", (name, player_id))
    item = c.fetchone()
    if item:
        c.execute("UPDATE items SET quantity = quantity + ? WHERE name = ? AND player_id = ?", (quantity, name, player_id))
    else:
        c.execute("INSERT INTO items (name, quantity, player_id) VALUES (?, ?, ?)", (name, quantity, player_id))
    conn.commit()
    conn.close()

def get_inventory(player_id):
    conn = sqlite3.connect("src/game.db")
    c = conn.cursor()
    c.execute("SELECT * FROM items WHERE player_id = ?", (player_id,))
    items = c.fetchall()
    conn.close()
    return items
    
def remove_item(name, quantity, player_id):
    conn = sqlite3.connect("src/game.db")
    c = conn.cursor()
    c.execute("SELECT * FROM items WHERE name = ? AND player_id = ?", (name, player_id))
    item = c.fetchone()
    if item:
        if item[2] > quantity:
            c.execute("UPDATE items SET quantity = quantity - ? WHERE name = ? AND player_id = ?", (quantity, name, player_id))
        else:
            c.execute("DELETE FROM items WHERE name = ? AND player_id = ?", (name, player_id))
    conn.commit()
    conn.close()

def add_exp(pokemon_id, exp = 1):
    conn = sqlite3.connect("src/game.db")
    c = conn.cursor()
    c.execute("UPDATE pokemon SET exp = exp + ? WHERE id = ?", (exp, pokemon_id))
    conn.commit()
    conn.close()

def deposit_pokemon(pokemon_id):
    conn = sqlite3.connect("src/game.db")
    c = conn.cursor()
    c.execute("UPDATE pokemon SET party = False WHERE id = ?", (pokemon_id,))
    conn.commit()
    conn.close()

def withdraw_pokemon(pokemon_id):
    conn = sqlite3.connect("src/game.db")
    c = conn.cursor()
    c.execute("UPDATE pokemon SET party = True WHERE id = ?", (pokemon_id,))
    conn.commit()
    conn.close()

def get_pokemon(pokemon_id):
    conn = sqlite3.connect("src/game.db")
    c = conn.cursor()
    c.execute("SELECT * FROM pokemon WHERE id = ?", (pokemon_id,))
    pokemon = c.fetchone()
    conn.close()
    return pokemon

def get_pokemon_by_player(player_id):
    conn = sqlite3.connect("src/game.db")
    c = conn.cursor()
    c.execute("SELECT * FROM pokemon WHERE player_id = ?", (player_id,))
    pokemon = c.fetchall()
    conn.close()
    return pokemon

def get_player_party(player_id):
    conn = sqlite3.connect("src/game.db")
    c = conn.cursor()
    c.execute("SELECT * FROM pokemon WHERE player_id = ? AND party = True", (player_id,))
    pokemon = c.fetchall()
    conn.close()
    return pokemon
