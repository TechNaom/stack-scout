# Tech stack

Facts as of 2026-11-27. Every number, date and licence below links to where it was checked.

## Assumed answers

- Where should it run? serverless

## Stack by layer

### api: Express

Small HTTP layer the team already knows.

Instead of Fastify: Fewer middleware packages | plugins the team uses.

| Project | Stars | Licence | Last activity | Archived | Latest release |
|---|---|---|---|---|---|
| [expressjs/express](https://github.com/expressjs/express) | [69687](https://github.com/expressjs/express) | [MIT](https://github.com/expressjs/express) | [2026-11-20](https://github.com/expressjs/express) | [no](https://github.com/expressjs/express) | [2026-10-01](https://github.com/expressjs/express) |
| [helmetjs/helmet](https://github.com/helmetjs/helmet) | [10512](https://github.com/helmetjs/helmet) | [MIT](https://github.com/helmetjs/helmet) | [2026-09-02](https://github.com/helmetjs/helmet) | [no](https://github.com/helmetjs/helmet) | [none](https://github.com/helmetjs/helmet) |

### storage: Postgres

Relational data with strong consistency.

Instead of MongoDB: The data is relational.

| Project | Stars | Licence | Last activity | Archived | Latest release |
|---|---|---|---|---|---|
| [brianc/node-postgres](https://github.com/brianc/node-postgres) | [12640](https://github.com/brianc/node-postgres) | to verify: no licence GitHub can identify | [2026-11-01](https://github.com/brianc/node-postgres) | [no](https://github.com/brianc/node-postgres) | [2026-08-15](https://github.com/brianc/node-postgres) |

Services: neon (price: to verify: pricing not checked yet)

## Capabilities

- Public REST API (api): open-source project
- Managed database (storage): managed service
- Memo template rules (api): build it yourself

## Risks

- api: Middleware order is easy to get wrong.

## Monthly cost

Estimate: 0 USD a month.

- neon: 0 USD

## To verify

- brianc/node-postgres licence: no licence GitHub can identify ([source](https://github.com/brianc/node-postgres))
- neon price: pricing not checked yet ([source](https://neon.tech/pricing))

## Accepted licence conflicts

None.
