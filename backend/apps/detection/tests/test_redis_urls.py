from django.test import SimpleTestCase

from config.redis_urls import redis_url_for_database


class RedisUrlConfigTests(SimpleTestCase):
    def test_redis_url_selects_logical_database_when_supported(self):
        self.assertEqual(
            redis_url_for_database('redis://localhost:6379/', 2, True),
            'redis://localhost:6379/2',
        )

    def test_redis_url_keeps_provider_url_when_database_indexes_are_unsupported(self):
        redis_url = 'rediss://default:secret@example.upstash.io:6379'

        self.assertEqual(redis_url_for_database(redis_url, 2, False), redis_url)
