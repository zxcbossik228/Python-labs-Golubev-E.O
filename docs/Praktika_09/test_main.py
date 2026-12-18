import json
import socket
import threading
import unittest
from main import TaskRepository, TaskService, TaskServer


class Tests(unittest.TestCase):
    def setUp(self):
        self.s = TaskService(TaskRepository())
        self.task = {'id': 1, 'title': 'Задача', 'priority': 2, 'status': 'new', 'assignee': 'Иван'}

    def test_create_and_get(self):
        self.assertTrue(self.s.execute({'command': 'CREATE', 'data': self.task})['ok'])
        self.assertEqual(self.s.execute({'command': 'GET', 'id': 1})['data']['title'], 'Задача')

    def test_duplicate(self):
        self.s.execute({'command': 'CREATE', 'data': self.task})
        self.assertFalse(self.s.execute({'command': 'CREATE', 'data': self.task})['ok'])

    def test_filter(self):
        self.s.execute({'command': 'CREATE', 'data': self.task})
        self.assertEqual(len(self.s.execute({'command': 'FILTER_BY_PRIORITY', 'priority': 2})['data']), 1)

    def test_update(self):
        self.s.execute({'command': 'CREATE', 'data': self.task})
        self.assertEqual(self.s.execute({'command': 'UPDATE', 'id': 1, 'data': {'status': 'done'}})['data']['status'], 'done')

    def test_delete(self):
        self.s.execute({'command': 'CREATE', 'data': self.task})
        self.assertTrue(self.s.execute({'command': 'DELETE', 'id': 1})['ok'])
        self.assertFalse(self.s.execute({'command': 'GET', 'id': 1})['ok'])

    def test_invalid_priority(self):
        self.assertFalse(self.s.execute({'command': 'CREATE', 'data': {**self.task, 'priority': 9}})['ok'])

    def test_socket_protocol(self):
        with TaskServer(('127.0.0.1', 0), self.s) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            with socket.create_connection(server.server_address, timeout=3) as sock:
                sock.sendall(b'{"command":"PING"}\n')
                response = sock.makefile('rb').readline()
            server.shutdown()
        self.assertEqual(json.loads(response)['data']['message'], 'pong')


if __name__ == '__main__':
    unittest.main()
