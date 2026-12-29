import unittest
from render_public import camera_control_label, route_allowed

class PublicRenderTest(unittest.TestCase):
    def test_precise_camera_control_labels(self):
        for label in ['Онлайн-трансляция', 'ОНЛАЙН-КАМЕРЫ', 'Live-камеры', 'Камера 2', 'Онлайн-камера 1']:
            self.assertTrue(camera_control_label(label),label)
        for label in ['Получить консультацию', 'Купить квартиру', 'Записаться на просмотр', 'Камера 2 — личный кабинет', 'Выключить камеру']:
            self.assertFalse(camera_control_label(label),label)
    def test_network_limit_keeps_media_and_auth_blocked(self):
        root='https://example.com/progress'
        self.assertFalse(route_allowed(root,'https://example.com/auth','GET','xhr',False,set()))
        self.assertFalse(route_allowed(root,'https://example.com/clip.m3u8','GET','fetch',False,set()))
        self.assertFalse(route_allowed(root,'https://example.com/progress','POST','xhr',False,set()))
        self.assertFalse(route_allowed(root,'https://other.example/player','GET','document',False,set()))
