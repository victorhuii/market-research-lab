"""Write copy-ready marketplace fields using the full actual demonstration output."""
from pathlib import Path
import json,re
HERE=Path(__file__).resolve().parent
package=HERE/'marketlab-research'
summary='Audit order-book CSVs, compare prediction baselines and market-making strategies, stress-test execution assumptions, and simulate price-time matching. Offline Python workflows with reproducible reports and explicit limitations.'
description='''Turn normalized top-of-book snapshots into an auditable offline research report. Use your own single-symbol CSV or generate seeded synthetic sessions to demonstrate the workflow.

The skill audits timestamps, sessions, depth and trade fields; creates causal features; separates chronological training, validation and test sessions; and compares a majority baseline, an imbalance heuristic and scaled logistic regression. It then compares fixed, inventory-aware and signal-aware quoting under touch, strict-through and queue-proxy fill assumptions.

Fee and event-latency sensitivity reuse frozen test signals rather than retraining models. Outputs include a complete Markdown report, machine-readable metrics, per-session outcomes, dataset and signal hashes, and explicit execution assumptions. A separate deterministic exchange simulator demonstrates limit/IOC orders, cancellation, maker-price matching, request deduplication, exact integer conservation and snapshot serialization.

Four self-contained Python scripts execute from temporary files. No repository installation, creator-hosted backend, API key, financial account, paid data source or external API call is required. CSVs remain in the buyer’s session. Scientific libraries are required for model fitting; other steps use Python’s standard library. The package includes MIT-licensed code and computed examples.

This is research tooling, not a trading service. Synthetic outcomes are demonstrations. User CSV authenticity and licensing are not verified. Queue position, own impact and liquidation costs are approximations or omitted. The skill does not promise returns, recommend investments or place actual trades.'''
limitations=[
 'Requires Python 3.12+ and the pinned scientific dependencies for model fitting. The agent must be able to run Python and handle local JSON artifacts.',
 'Maximum 5,000 snapshots, one symbol, and at least five chronological sessions. Input must follow the exact normalized top-of-book CSV schema; raw feed adapters are not included.',
 'Synthetic data contains designed imbalance persistence; results are not evidence of real-world profitability. Imported data remains unauthenticated.',
 'Fill/queue models are sensitivity assumptions. Event latency is not measured network latency. Market impact, funding, capital, margin and liquidation costs are omitted.',
 'Inventory resets at session boundaries after midpoint marking. P&L is cash units, not an annualized investment return.',
 'Model selection uses validation sessions, but repeated exploration reuses the test set. Sensitivity comparisons are not fresh independent holdouts.',
 'The exchange simulator is in memory. It has no durable journal, broker connection, self-trade prevention or capital/risk enforcement.',
 'Different numerical libraries or platforms may slightly change floating-point model results. Content hashes do not authenticate data origin.'
]
fields={'version':'1.0.0','title':'Order Book Research and Exchange Simulator','summary':summary,'description':description,
 'compatibility_note':'Python 3.12+; terminal execution and authorized local artifact handling. Model fitting needs NumPy, SciPy and scikit-learn with the supplied dependency pins. No network or financial account access.',
 'categories':['Research & Analysis','Trading & Investing','Education & Learning'],
 'tags':['order book','market microstructure','CSV analysis','market making','exchange simulator','backtesting','execution sensitivity','reproducible research','Python'],
 'use_cases':['Audit normalized order-book datasets before research','Compare causal prediction baselines on session holdouts','Stress-test fee, latency and fill assumptions without retraining','Teach price-time matching, IOC orders and integer conservation','Produce reproducible research evidence and portfolio case studies'],
 'permissions':{'python_execution':True,'file_scope':'Only user-authorized input and output artifacts, managed by the agent; runtime scripts use stdin/stdout.','network':False,'environment_variables':False,'financial_accounts':False,'agensi_tools':[]},
 'known_limitations':limitations,
 'pricing':{'model':'one-time','recommended_usd':9,'rationale':'A bounded offline workflow with tested scripts and reports; no ongoing hosted service justifies a subscription. Pricing reflects packaging and convenience, not source exclusivity or promised financial returns. This recommendation has not been demand-tested.'},
 'example_prompts':[
  'Generate five synthetic sessions of 60 snapshots with seed 12. Compare all prediction and quoting baselines, then report fee sensitivity at 0, 1 and 3 bps and latency at 1, 2 and 5 events.',
  'Audit my normalized order-book CSV. If it passes, run chronological research and explain which execution assumptions drive the results. Do not replace my file with synthetic data.',
  'Simulate a three-unit sell limit at 100 ticks followed by a two-unit IOC buy at 101. Show maker price, remaining depth and cash/inventory conservation.'
 ],
 'see_it_in_action':{'request':'Generate five synthetic sessions of 60 snapshots with seed 12. Produce a complete model/strategy comparison and default 3×3 fee/latency sensitivity report. Do not use live data.','full_result':(package/'examples/synthetic-report.md').read_text()},
 'faq':[
  {'question':'Does it trade or connect my exchange?','answer':'No. All orders are simulated. No accounts, credentials or live execution are used.'},
  {'question':'Can I use my own CSV?','answer':'Yes, if it uses the documented single-symbol snapshot schema and meets session, row and field constraints.'},
  {'question':'Can a profitable simulation establish a trading edge?','answer':'No. Data and execution assumptions limit interpretation; independent real-data validation and realistic execution modeling remain necessary.'},
  {'question':'Are example results generated or computed?','answer':'They are computed from the shipped scripts and included in full, with reproducible requests and hashes.'}
 ]}
assert len(fields['title'])<=60 and len(summary)<=300
for key in ['title','summary','description','compatibility_note','known_limitations','faq']:
 assert not re.search(r'https?://|www\.',json.dumps(fields[key])),key
(HERE/'marketplace.json').write_text(json.dumps(fields,indent=2,ensure_ascii=False)+'\n')
lines=['# Marketplace submission copy','','## Title','',fields['title'],'','## Summary','',summary,'','## Description','',description,'','## Compatibility','',fields['compatibility_note'],'','## Categories','',', '.join(fields['categories']),'','## Tags','',', '.join(fields['tags']),'','## Use cases','']
lines+=['- '+s for s in fields['use_cases']]
lines+=['','## Recommended pricing','','$9 one-time. '+fields['pricing']['rationale'],'','## Permissions','',fields['permissions']['file_scope']+' Python execution is required. No network, account, environment-variable or Agensi tool access.','','## Known limitations','']
lines+=['- '+s for s in limitations]
lines+=['','## Example prompts','']+['- '+s for s in fields['example_prompts']]
lines+=['','## FAQ','']
for f in fields['faq']:lines+=[f['question'],'',f['answer'],'']
lines+=['## See it in action — full computed result','',fields['see_it_in_action']['request'],'',fields['see_it_in_action']['full_result']]
(HERE/'MARKETPLACE.md').write_text('\n'.join(lines))
print('Listing prepared:',len(fields['title']),'title characters;',len(summary),'summary characters; full computed report included.')
