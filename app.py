from flask import Flask, render_template
from darkan_api import *
import threading

app = Flask(__name__)
@app.route('/')
def index():
    return render_template('index.html', playercount=getPlayerCount())

@app.route('/players')
def players():
    return render_template('players.html')


@app.route('/skill-hub')
def skill_hub():
    return render_template('skill-hub.html')


if __name__ == '__main__':
    threading.Thread(target=loopUpdate).start()
    app.run(debug=True)