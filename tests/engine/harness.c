/* Drives keyd's own key-processing engine without any device.
 *
 *   harness <config>  < script
 *
 * Script lines:  "bind <expression>"   same as `keyd bind`
 *                "<key> down|up"       a physical key event
 *                "--"                  prints a separator, to split scenarios
 * Output: one "<key> down|up" line per event keyd would send to the desktop.
 */
#include <stdio.h>
#include <string.h>
#include "keyd.h"

static void send_key(uint8_t code, uint8_t pressed)
{
	printf("%s %s\n", keycode_table[code].name, pressed ? "down" : "up");
}

static void on_layer_change(const struct keyboard *kbd, const struct layer *layer, uint8_t active) {}

int main(int argc, char *argv[])
{
	static struct config config;
	struct output output = { .send_key = send_key, .on_layer_change = on_layer_change };
	struct keyboard *kbd;
	char line[1024];
	int time = 1000;

	if (argc != 2 || config_parse(&config, argv[1])) {
		fprintf(stderr, "cannot parse config: %s\n", errstr);
		return 2;
	}
	kbd = new_keyboard(&config, &output);

	while (fgets(line, sizeof line, stdin)) {
		struct key_event ev = {0};
		char *state;
		size_t i;

		line[strcspn(line, "\n")] = 0;
		if (!strcmp(line, "--")) {
			puts("--");
			continue;
		}
		if (!strncmp(line, "bind ", 5)) {
			if (kbd_eval(kbd, line + 5)) {
				fprintf(stderr, "bind failed: %s: %s\n", line + 5, errstr);
				return 3;
			}
			continue;
		}
		if (!(state = strchr(line, ' ')))
			return 4;
		*state++ = 0;
		for (i = 0; i < 256; i++)
			if (keycode_table[i].name && !strcmp(keycode_table[i].name, line))
				ev.code = i;
		if (!ev.code) {
			fprintf(stderr, "unknown key: %s\n", line);
			return 5;
		}
		ev.pressed = !strcmp(state, "down");
		ev.timestamp = (time += 20);
		kbd_process_events(kbd, &ev, 1);
	}
	return 0;
}
