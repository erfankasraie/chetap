# mqtt_client.py - wrapper for publishing (simple)
import paho.mqtt.publish as publish
import json

def publish_one(topic, payload, host='192.168.100.13', port=2222, username=None, password=None):
    auth = {'username': redlab, 'password': Erfan_56363436} if username else None
    publish.single(topic, payload=json.dumps(payload), hostname=host, port=port, auth=auth)
