# SPDX-License-Identifier: GPL-2.0-only
PREFIX ?= /usr/local

install:
	install -Dm755 power-watch $(DESTDIR)$(PREFIX)/bin/power-watch
	install -Dm644 power-watch.bt $(DESTDIR)$(PREFIX)/share/power-watch/power-watch.bt
	install -Dm644 -t $(DESTDIR)/etc/systemd/system power-watch.service power-watch-trace.service
	sed -i 's|/usr/local/|$(PREFIX)/|' $(DESTDIR)/etc/systemd/system/power-watch.service $(DESTDIR)/etc/systemd/system/power-watch-trace.service

.PHONY: install
