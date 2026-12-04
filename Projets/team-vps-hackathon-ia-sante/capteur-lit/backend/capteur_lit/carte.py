# -*- coding: utf-8 -*-
"""Réglage du capteur (carte ESP32-S3) par son câble USB : changer de Wi-Fi, ou installer le programme sur une carte neuve.

À faire à chaque fois que le Wi-Fi change (autre téléphone, autre salle, autre ordinateur) : la carte garde en
mémoire le nom du Wi-Fi, son mot de passe, l'adresse de l'ordinateur à qui envoyer ses mesures et l'émetteur
qu'elle écoute. La carte doit être branchée sur la machine où tourne ce service.

S'appuie sur l'outil `provision.py` et sur le programme du projet open source RuView (licence MIT, voir
`materiel/LICENCE-RuView.txt`), recompilé avec nos ajouts. Besoin de : `pip install esptool esp-idf-nvs-partition-gen pyserial`.
"""
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading

ICI = os.path.dirname(os.path.abspath(__file__))
MATERIEL = os.path.join(ICI, 'materiel')
VITESSE = 230400           # au-delà, la liaison par câble s'est montrée peu fiable sur une de nos cartes
_verrou = threading.Lock()


def ports():
    """Cartes branchées en USB : [{'port': 'COM4', 'nom': 'USB-Enhanced-SERIAL CH343 (COM4)'}]."""
    try:
        from serial.tools import list_ports
    except ImportError:
        return []
    return [{'port': p.device, 'nom': p.description or p.device} for p in list_ports.comports() if p.vid is not None]


def wifi_actuel():
    """Le Wi-Fi auquel cet ordinateur est connecté : nom, identifiant de la borne (l'émetteur que la carte écoutera)
    et adresse de cet ordinateur sur ce réseau. Ce qui ne peut pas être lu est laissé vide, à saisir à la main."""
    resultat = {'ssid': '', 'emetteur': '', 'adresse': ''}
    try:                                          # adresse de cet ordinateur sur le réseau qui mène à l'extérieur
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(('10.255.255.255', 1))
        resultat['adresse'] = s.getsockname()[0]
        s.close()
    except OSError:
        pass
    try:
        if sys.platform == 'win32':
            sortie = subprocess.run(['netsh', 'wlan', 'show', 'interfaces'], capture_output=True, timeout=5).stdout.decode('cp850', 'replace')
            m = re.search(r'^\s*SSID\s*:\s*(.+?)\s*$', sortie, re.M)
            if m:
                resultat['ssid'] = m.group(1)
            m = re.search(r'((?:[0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2})', sortie[sortie.find('SSID'):])
            if m:
                resultat['emetteur'] = m.group(1).lower()
        elif shutil.which('nmcli'):
            sortie = subprocess.run(['nmcli', '-t', '-f', 'active,ssid,bssid', 'dev', 'wifi'], capture_output=True, timeout=5).stdout.decode('utf-8', 'replace')
            for ligne in sortie.splitlines():
                if ligne.startswith(('yes:', 'oui:')):
                    _, ssid, bssid = ligne.split(':', 2)
                    resultat['ssid'], resultat['emetteur'] = ssid, bssid.replace('\\', '').lower()
    except Exception:
        pass
    return resultat


def _lance(commande, secret=None):
    """Lance un outil en ligne de commande et rend (réussite, dernières lignes de sa sortie, sans le mot de passe)."""
    try:
        r = subprocess.run(commande, capture_output=True, timeout=180)
    except subprocess.TimeoutExpired:
        return False, 'Pas de réponse de la carte en 3 minutes.'
    except OSError as e:
        return False, 'Outil introuvable : %s' % e
    sortie = (r.stdout + r.stderr).decode('utf-8', 'replace').replace('\r', '\n')
    if secret:
        sortie = sortie.replace(secret, '***')
    lignes = [l.strip() for l in sortie.splitlines() if l.strip() and not l.startswith(('Writing at', 'Reading from'))]
    return r.returncode == 0, '\n'.join(lignes[-14:])


def regler(port, ssid, mot_de_passe, adresse, emetteur='', numero=2, port_mesures=5005):
    """Enregistre dans la carte le Wi-Fi à utiliser. `adresse` : celle de l'ordinateur qui reçoit les mesures.
    `emetteur` : identifiant (AA:BB:CC:DD:EE:FF) de l'appareil que la carte écoute, en général la borne Wi-Fi."""
    if not port or not ssid or not adresse:
        return False, 'Il manque le port de la carte, le nom du Wi-Fi ou l\'adresse de l\'ordinateur.'
    if not re.fullmatch(r'\d{1,3}(\.\d{1,3}){3}', adresse):
        return False, 'L\'adresse de l\'ordinateur doit ressembler à 192.168.1.20.'
    if emetteur and not re.fullmatch(r'([0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}', emetteur):
        return False, 'L\'émetteur doit ressembler à aa:bb:cc:dd:ee:ff.'
    with _verrou:
        memoire = tempfile.mkdtemp(prefix='capteur_lit_')      # l'outil y note les réglages, mot de passe compris : effacé aussitôt
        try:
            commande = [sys.executable, os.path.join(MATERIEL, 'provision.py'), '--port', port, '--baud', str(VITESSE), '--ssid', ssid,
                        '--password', mot_de_passe or '', '--target-ip', adresse, '--target-port', str(int(port_mesures)),
                        '--node-id', str(int(numero)), '--state-dir', memoire]
            if emetteur:
                commande += ['--filter-mac', emetteur.lower()]
            return _lance(commande, secret=mot_de_passe or None)
        finally:
            shutil.rmtree(memoire, ignore_errors=True)


def installer(port):
    """Installe le programme sur une carte ESP32-S3 neuve (ou le réinstalle). Les réglages Wi-Fi sont à refaire ensuite."""
    if not port:
        return False, 'Aucune carte choisie.'
    fichiers = [('0x0', 'bootloader.bin'), ('0x8000', 'partition-table.bin'), ('0xf000', 'ota_data_initial.bin'), ('0x20000', 'esp32-csi-node.bin')]
    commande = [sys.executable, '-m', 'esptool', '--chip', 'esp32s3', '--port', port, '--baud', str(VITESSE), 'write-flash', '--flash-mode', 'dio', '--flash-size', '8MB']
    for adresse, nom in fichiers:
        chemin = os.path.join(MATERIEL, nom)
        if not os.path.isfile(chemin):
            return False, 'Fichier du programme manquant : %s' % nom
        commande += [adresse, chemin]
    with _verrou:
        return _lance(commande)
