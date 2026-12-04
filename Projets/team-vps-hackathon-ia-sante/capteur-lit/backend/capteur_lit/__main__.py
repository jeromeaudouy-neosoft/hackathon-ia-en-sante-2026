# -*- coding: utf-8 -*-
"""Lancement du service seul :  python -m capteur_lit [--source udp:5005] [--port 8765] [--donnees dossier] [--reseau]"""
import argparse

import uvicorn

from .service import creer_app


def main():
    p = argparse.ArgumentParser(description='Service du capteur de lit par Wi-Fi')
    p.add_argument('--source', default='udp:5005', help='udp:<port> (les cartes envoient ici) ou ws://… (derrière le logiciel de réception RuView)')
    p.add_argument('--port', type=int, default=8765, help="port de l'interface et de l'API")
    p.add_argument('--donnees', default='.', help='dossier des réglages (capteur_lit.json) et de la clé (cle_openai.txt)')
    p.add_argument('--cle', default=None, help='fichier contenant la clé OpenAI (défaut : <donnees>/cle_openai.txt, sinon variable OPENAI_API_KEY)')
    p.add_argument('--alarme-url', default=None, help="adresse à prévenir à chaque alerte (POST en JSON)")
    p.add_argument('--reseau', action='store_true', help='accessible depuis les autres appareils du réseau (sinon : cette machine seulement)')
    a = p.parse_args()
    uvicorn.run(creer_app(a.source, a.donnees, a.cle, a.alarme_url), host='0.0.0.0' if a.reseau else '127.0.0.1', port=a.port, log_level='warning')


if __name__ == '__main__':
    main()
