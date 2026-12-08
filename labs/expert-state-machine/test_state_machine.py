import unittest
from state_machine import Observation, TemporalRule


def obs(t, stream='A', roi=1, track='1', revision=1, **kw):
    values = dict(timestamp=float(t), sequence=int(t), stream=stream, roi=roi, track=track,
                  revision=revision, inside=True, qualified=True, related_count=1)
    values.update(kw)
    return Observation(**values)


class TemporalTests(unittest.TestCase):
    def test_duration_boundary(self):
        rule = TemporalRule()
        self.assertEqual([rule.consume(obs(i)) for i in range(4)], [False, False, False, True])

    def test_scope_isolation(self):
        rule = TemporalRule(duration=0)
        self.assertTrue(rule.consume(obs(0, 'A')))
        self.assertTrue(rule.consume(obs(0, 'B')))
        self.assertTrue(rule.consume(obs(0, 'A', roi=2)))
        self.assertTrue(rule.consume(obs(0, 'A', track='2')))

    def test_duplicate_does_not_advance_time(self):
        rule = TemporalRule()
        rule.consume(obs(0))
        self.assertFalse(rule.consume(obs(3, sequence=0)))
        self.assertEqual(next(iter(rule.states.values())).last_timestamp, 0)

    def test_out_of_order_is_ignored(self):
        rule = TemporalRule()
        rule.consume(obs(1))
        rule.consume(obs(2))
        self.assertFalse(rule.consume(obs(1.5, sequence=3)))
        self.assertEqual(next(iter(rule.states.values())).last_timestamp, 2)

    def test_gap_breaks_continuity(self):
        rule = TemporalRule()
        rule.consume(obs(0))
        rule.consume(obs(1))
        self.assertFalse(rule.consume(obs(4)))
        self.assertEqual(next(iter(rule.states.values())).since, 4)

    def test_negative_observation_resets_duration(self):
        rule = TemporalRule()
        for i in (0, 1, 2): rule.consume(obs(i))
        self.assertFalse(rule.consume(obs(3, related_count=0)))
        self.assertFalse(rule.consume(obs(4)))

    def test_cooldown_boundary(self):
        rule = TemporalRule(duration=0)
        self.assertEqual([i for i in range(6) if rule.consume(obs(i))], [0, 5])

    def test_revision_restarts_and_stale_revision_cannot_return(self):
        rule = TemporalRule()
        for i in (0, 1, 2): rule.consume(obs(i))
        self.assertFalse(rule.consume(obs(3, revision=2)))
        self.assertFalse(rule.consume(obs(4, revision=1)))
        self.assertEqual(rule.revisions['A'], 2)

    def test_finish_and_close_cleanup(self):
        rule = TemporalRule(duration=0)
        rule.consume(obs(0)); rule.consume(obs(0, 'B'))
        rule.finish('A', '1')
        self.assertEqual(len(rule.states), 1)
        rule.close('B')
        self.assertFalse(rule.states)

    def test_other_stream_clock_does_not_expire_state(self):
        rule = TemporalRule()
        rule.consume(obs(0, 'A'))
        rule.consume(obs(100, 'B'))
        self.assertTrue(any(k[0] == 'A' for k in rule.states))

    def test_ttl_removes_idle_tracks(self):
        rule = TemporalRule()
        rule.consume(obs(0, track='old'))
        rule.consume(obs(31, track='new'))
        self.assertFalse(any(k[3] == 'old' for k in rule.states))

    def test_bad_time_rejected(self):
        with self.assertRaises(ValueError): TemporalRule(ttl=1, max_gap=2)
        with self.assertRaises(ValueError): TemporalRule().consume(obs(0, timestamp=float('nan')))


if __name__ == '__main__': unittest.main()
