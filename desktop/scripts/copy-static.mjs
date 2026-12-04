import { cpSync, mkdirSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const dist = join(root, 'dist');

mkdirSync(join(dist, 'renderer'), { recursive: true });
for (const file of ['index.html', 'styles.css', 'fonts.css']) {
  cpSync(join(root, 'src', 'renderer', file), join(dist, 'renderer', file));
}
cpSync(join(root, 'assets'), join(dist, 'assets'), { recursive: true });
