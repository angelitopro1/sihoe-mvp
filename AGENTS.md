# Repository Guidelines

## Project Structure & Module Organization

This repository is currently a minimal MVP scaffold. The root contains `README.md`; no application source, test suite, or build configuration has been committed yet. Keep root-level files limited to project-wide documentation and configuration.

As the project grows, use a predictable layout:

- `src/` for application code, organized by feature or domain.
- `tests/` for integration and end-to-end tests; keep unit tests beside their modules when practical.
- `public/` or `assets/` for static files such as images and fonts.
- `docs/` for architecture notes and operational documentation.

Update `README.md` whenever the layout or setup process changes.

## Build, Test, and Development Commands

No build system or package manager is configured yet. When adding one, expose a small, consistent command set and document it in `README.md`. For a Node.js project, prefer scripts such as:

- `npm run dev` — start the local development server.
- `npm run build` — produce a production build.
- `npm test` — run the automated test suite.
- `npm run lint` — check formatting and code quality.

Contributors should run the relevant build, test, and lint commands before opening a pull request.

## Coding Style & Naming Conventions

Adopt the formatter and linter standard for the chosen language, commit their configuration, and avoid manual style exceptions. Use two-space indentation for JSON, YAML, JavaScript, and TypeScript. Prefer descriptive names: `camelCase` for variables and functions, `PascalCase` for classes and UI components, and kebab-case for general filenames. Keep modules focused and avoid unrelated changes in the same patch.

## Testing Guidelines

Add tests with every bug fix and significant feature. Name tests after the behavior under test, for example `user-login.test.ts`. Cover success paths, validation failures, and important edge cases. Do not merge changes with failing tests; document any intentional coverage gap in the pull request.

## Commit & Pull Request Guidelines

The history currently contains only `Initial commit`, so no established convention exists. Use short, imperative commit subjects such as `Add student registration flow`. Keep commits logically scoped.

Pull requests should explain the problem and solution, list verification steps, link relevant issues, and include screenshots or recordings for visible UI changes. Call out migrations, configuration changes, and follow-up work explicitly. Never commit secrets; provide sanitized examples in files such as `.env.example`.
