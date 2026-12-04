import { app } from 'electron';
import { mkdirSync, rmSync, writeFileSync } from 'node:fs';
import { homedir } from 'node:os';
import { join } from 'node:path';

export const HIDDEN_FLAG = '--hidden';

export interface LoginLauncher {
  apply(enabled: boolean): void;
  launchedHidden(): boolean;
}

class ElectronLoginLauncher implements LoginLauncher {
  apply(enabled: boolean): void {
    app.setLoginItemSettings({ openAtLogin: enabled, args: [HIDDEN_FLAG] });
  }

  launchedHidden(): boolean {
    return process.argv.includes(HIDDEN_FLAG) || app.getLoginItemSettings().wasOpenedAtLogin === true;
  }
}

class XdgLoginLauncher implements LoginLauncher {
  private readonly entry = join(process.env.XDG_CONFIG_HOME || join(homedir(), '.config'), 'autostart', 'school-bell.desktop');

  apply(enabled: boolean): void {
    if (!enabled) {
      rmSync(this.entry, { force: true });
      return;
    }
    const executable = process.env.APPIMAGE || process.execPath;
    mkdirSync(join(this.entry, '..'), { recursive: true });
    writeFileSync(
      this.entry,
      [
        '[Desktop Entry]',
        'Type=Application',
        `Name=${app.getName()}`,
        `Exec="${executable}" ${HIDDEN_FLAG}`,
        'X-GNOME-Autostart-enabled=true',
        '',
      ].join('\n'),
    );
  }

  launchedHidden(): boolean {
    return process.argv.includes(HIDDEN_FLAG);
  }
}

class DevelopmentLoginLauncher implements LoginLauncher {
  apply(): void {}

  launchedHidden(): boolean {
    return process.argv.includes(HIDDEN_FLAG);
  }
}

export function createLoginLauncher(): LoginLauncher {
  if (!app.isPackaged) return new DevelopmentLoginLauncher();
  return process.platform === 'linux' ? new XdgLoginLauncher() : new ElectronLoginLauncher();
}
