// Commit rules checked in CI. They mirror .githooks/commit-msg (from Univers42/scripts), which gives
// the same verdict on your machine; `python3 scripts/conventions.py --self-test` proves the two agree.
// CI is a little stricter: the type must be lowercase and a space must follow the colon.
const FORBIDDEN = /WIP|squash!|debug|temporary|fixup!/i;

export default {
  defaultIgnores: false, // the hook rejects fixup!, squash! and bare reverts; merges are skipped by git log --no-merges
  plugins: [
    {
      rules: {
        'forbidden-words': ({ raw }) => {
          const found = (raw ?? '').match(FORBIDDEN);
          return [!found, `remove "${found?.[0]}": the message must not contain WIP, squash!, debug, temporary or fixup!`];
        },
      },
    },
  ],
  rules: {
    'type-empty': [2, 'never'],
    'type-enum': [2, 'always', ['feat', 'fix', 'docs', 'refactor', 'test', 'chore', 'style', 'perf', 'ci', 'build', 'revert']],
    'scope-empty': [2, 'never'],
    'subject-empty': [2, 'never'],
    'subject-min-length': [2, 'always', 25],
    'subject-max-length': [2, 'always', 170],
    'subject-case': [2, 'always', 'sentence-case'],
    'subject-full-stop': [2, 'never', '.'],
    'forbidden-words': [2, 'always'],
  },
};
