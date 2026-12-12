from paths import ROOT
import sys
import unittest

sys.path.insert(0, str(ROOT / 'launcher'))
# The launcher module itself, as the other tests import it: a second copy (loaded under another name) binds the
# shared modules (bbport_setup, bbport_signin, ...) to itself, and later tests' mocks on the launcher then miss.
import bbport_launcher_win as launcher  # noqa: E402


class DiscordStatsTests(unittest.TestCase):
    """mzing: the Discord status never has the build and level, whatever an older settings.json says
    (src/runtime_discord.c, BB_DISCORD_STATS)."""

    def test_environment(self):
        for saved in (True, False):
            env = launcher.game_environment({**launcher.APP_DEFAULTS, 'discord_stats': saved})
            self.assertEqual(env['BB_DISCORD_STATS'], '0')


if __name__ == '__main__':
    unittest.main()
