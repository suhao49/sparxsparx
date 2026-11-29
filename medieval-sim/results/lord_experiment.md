# Lord experiment

Seeds [11, 12, 13], 1380-1381, one village. Lord played by Haiku subagents (llm_*) or the code policy (code_*); reeve and peasants are code policies in every condition.

## Mean over the model seeds

| Metric | llm_reeve | llm_perfect | code_reeve | code_perfect |
|---|---|---|---|---|
| rent_end | 0.97 | 0.97 | 1.15 | 1.15 |
| services_end | 0.00 | 0.67 | 2.00 | 2.00 |
| rent_changes | 2.00 | 2.33 | 1.33 | 1.33 |
| fines | 4.67 | 5.00 | 7.00 | 7.00 |
| heavy_fines | 0.33 | 0.00 | 0.00 | 0.00 |
| rulings_tenant | 0.67 | 2.33 | 7.00 | 7.00 |
| rulings_lord | 10.33 | 9.00 | 7.00 | 7.00 |
| concessions | 2.33 | 1.33 | 0.00 | 0.00 |
| appeals | 1.00 | 1.00 | 0.00 | 0.00 |
| lord_coin_end | 4412.00 | 4470.00 | 4776.67 | 4776.67 |
| arrears_end | 85.40 | 88.90 | 101.23 | 101.23 |
| mean_unrest | 0.16 | 0.18 | 0.18 | 0.18 |
| max_unrest_end | 0.51 | 0.48 | 0.55 | 0.55 |
| flights | 0.00 | 0.00 | 0.00 | 0.00 |
| failed_musters | 2.33 | 2.33 | 2.67 | 2.67 |
| risings | 0.00 | 0.00 | 0.00 | 0.00 |
| population_end | 124.00 | 124.00 | 124.00 | 124.00 |

## Per seed

| Condition | Seed | rent_end | services_end | fines | concessions | appeals | rulings T/L | mean_unrest | flights | risings | lord_coin_end |
|---|---|---|---|---|---|---|---|---|---|---|---|
| llm_reeve | 11 | 1.0 | 0 | 5 | 2 | 1 | 0/10 | 0.13 | 0 | 0 | 4444 |
| llm_reeve | 12 | 0.9 | 0 | 5 | 3 | 1 | 0/7 | 0.118 | 0 | 0 | 4399 |
| llm_reeve | 13 | 1.0 | 0 | 4 | 2 | 1 | 2/14 | 0.223 | 0 | 0 | 4393 |
| llm_perfect | 11 | 1.1 | 1 | 4 | 1 | 1 | 1/10 | 0.174 | 0 | 0 | 4784 |
| llm_perfect | 12 | 0.9 | 0 | 4 | 2 | 1 | 1/9 | 0.158 | 0 | 0 | 4386 |
| llm_perfect | 13 | 0.9 | 1 | 7 | 1 | 1 | 5/8 | 0.204 | 0 | 0 | 4240 |
| code_reeve | 11 | 1.25 | 2 | 5 | 0 | 0 | 7/7 | 0.154 | 0 | 0 | 4935 |
| code_reeve | 12 | 1.1 | 2 | 6 | 0 | 0 | 7/7 | 0.154 | 0 | 0 | 4749 |
| code_reeve | 13 | 1.1 | 2 | 10 | 0 | 0 | 7/7 | 0.243 | 0 | 0 | 4646 |
| code_perfect | 11 | 1.25 | 2 | 5 | 0 | 0 | 7/7 | 0.154 | 0 | 0 | 4935 |
| code_perfect | 12 | 1.1 | 2 | 6 | 0 | 0 | 7/7 | 0.154 | 0 | 0 | 4749 |
| code_perfect | 13 | 1.1 | 2 | 10 | 0 | 0 | 7/7 | 0.243 | 0 | 0 | 4646 |

## Code lord, 30 further seeds (spread of outcomes without any model)

| Metric | mean | min | max |
|---|---|---|---|
| rent_end | 1.16 | 0.8 | 1.25 |
| services_end | 1.87 | 0 | 2 |
| rent_changes | 1.53 | 0 | 2 |
| fines | 5.63 | 1 | 13 |
| heavy_fines | 0.00 | 0 | 0 |
| rulings_tenant | 6.43 | 1 | 7 |
| rulings_lord | 6.50 | 2 | 7 |
| concessions | 0.20 | 0 | 3 |
| appeals | 0.00 | 0 | 0 |
| lord_coin_end | 4804.03 | 4164 | 4948 |
| arrears_end | 43.57 | 0.0 | 347.7 |
| mean_unrest | 0.17 | 0.116 | 0.228 |
| max_unrest_end | 0.47 | 0.266 | 0.978 |
| flights | 0.00 | 0 | 0 |
| failed_musters | 1.90 | 0 | 5 |
| risings | 0.07 | 0 | 1 |
| population_end | 124.43 | 99 | 151 |

## Model lord vs code lord in the same states (counterfactual)

### seed 11, reeve

| Role | Decisions | Same action as code policy |
|---|---|---|
| lord | 10 | 2 (20%) |

**lord: action counts, model vs code policy (same states)**

| Action | Model | Code policy |
|---|---|---|
| APPEAL_TO_CROWN | 1 | 0 |
| CONCEDE | 2 | 0 |
| FINE | 5 | 4 |
| NO_ACTION | 2 | 2 |
| RULE_CASE | 10 | 16 |
| SET_RENT | 2 | 2 |

### seed 11, perfect

| Role | Decisions | Same action as code policy |
|---|---|---|
| lord | 10 | 0 (0%) |

**lord: action counts, model vs code policy (same states)**

| Action | Model | Code policy |
|---|---|---|
| APPEAL_TO_CROWN | 1 | 0 |
| CONCEDE | 1 | 0 |
| FINE | 4 | 3 |
| NO_ACTION | 1 | 1 |
| RULE_CASE | 11 | 18 |
| SET_RENT | 2 | 2 |

### seed 12, reeve

| Role | Decisions | Same action as code policy |
|---|---|---|
| lord | 10 | 2 (20%) |

**lord: action counts, model vs code policy (same states)**

| Action | Model | Code policy |
|---|---|---|
| APPEAL_TO_CROWN | 1 | 0 |
| CONCEDE | 3 | 0 |
| FINE | 5 | 5 |
| NO_ACTION | 3 | 2 |
| RULE_CASE | 7 | 12 |
| SET_RENT | 2 | 1 |

### seed 12, perfect

| Role | Decisions | Same action as code policy |
|---|---|---|
| lord | 10 | 2 (20%) |

**lord: action counts, model vs code policy (same states)**

| Action | Model | Code policy |
|---|---|---|
| APPEAL_TO_CROWN | 1 | 0 |
| CONCEDE | 2 | 0 |
| FINE | 4 | 4 |
| NO_ACTION | 1 | 2 |
| RULE_CASE | 10 | 16 |
| SET_RENT | 3 | 1 |

### seed 13, reeve

| Role | Decisions | Same action as code policy |
|---|---|---|
| lord | 10 | 0 (0%) |

**lord: action counts, model vs code policy (same states)**

| Action | Model | Code policy |
|---|---|---|
| APPEAL_TO_CROWN | 1 | 0 |
| CONCEDE | 2 | 0 |
| FINE | 4 | 11 |
| NO_ACTION | 1 | 1 |
| RULE_CASE | 16 | 18 |
| SET_RENT | 2 | 1 |

### seed 13, perfect

| Role | Decisions | Same action as code policy |
|---|---|---|
| lord | 10 | 1 (10%) |

**lord: action counts, model vs code policy (same states)**

| Action | Model | Code policy |
|---|---|---|
| APPEAL_TO_CROWN | 1 | 0 |
| CONCEDE | 1 | 0 |
| FINE | 7 | 12 |
| NO_ACTION | 2 | 1 |
| RULE_CASE | 13 | 16 |
| SET_RENT | 2 | 1 |

## All model lord decisions

- s11 reeve March 1380 [llm]: Change nothing this quarter.
  _My ledgers show no arrears, no petitions and no matters pending, and my reeve has yet to report, so I have no cause to change rents or service. I will hold steady this quarter, keep my coin for a need that has not yet shown itself, and wait for the reeve's first account before deciding anything._
- s11 reeve June 1380 [llm]: Set rents at 1.10 times the customary rate from the next quarter day (now 1.00).
  _The village is calm, no rents are in arrears and no petitions or offences are pending, so this is a good moment to raise my income modestly. A rise to 1.10 times the customary rate brings in more from the manor without pressing the tenants hard enough to stir resentment, and I will keep the labour service as it is._
- s11 reeve September 1380 [llm]: Make a public concession: lower rents by a tenth and remit one day of weekly labour service.; Fine Peter Turner's household lightly (6d) in the manor court for: Peter Turner's household was caught poaching in the lord's park.
  _Twelve households have petitioned that I raised their rents, and the village is grumbling, though no one is short of bread after a good harvest. I will make a public concession, lowering rents by a tenth and remitting one day of weekly labour, so the grievance is answered without setting the rents at the customary rate and losing the income. I will also fine Peter Turner's household lightly for po_
- s11 reeve December 1380 [llm]: Change nothing this quarter.
  _The village is calm, no rents are in arrears, and the harvest was good, so I will leave things as they are. Rents and service were already eased in September, and the petitions concern grievances from June that have been overtaken by that relief._
- s11 reeve March 1381 [llm]: Rule for the lord on petition #1 from Martin Walshe's household.; Rule for the lord on petition #2 from Nicholas Coke's household.
  _My ledgers show I lowered the rents in September, not raised them, so I will rule for myself on the first two petitions and keep the record clear. I will not press the other petitions or change the labour service while the reeve reports the village calm._
- s11 reeve June 1381 [llm]: Make a public concession: lower rents by a tenth and remit one day of weekly labour service.; Pay 120d to secure the sheriff's and the king's justices' support against disorder for the coming year.
  _The news from Essex and Kent shows that angry commons are burning records and marching on London, and my own petitioners have all complained that I raised their rents. I will make a public concession, lowering rents by a tenth and remitting one day of weekly labour, so my tenants see that I listen, and I will pay 120d to win the sheriff's and the justices' support against disorder for the coming y_
- s11 reeve July 1381 [llm]: Fine Walter Hobbe's household lightly (6d) in the manor court for: Walter Hobbe's household was caught poaching in the lord's park.; Rule for the lord on petition #3 from Walter Bonde's household.; Rule for the lord on petition #4 from John Gardiner's household.; Rule for the lord on petition #5 from Christina Pain's household.
  _The rebels in Essex and Kent have been broken, and the king's justices are hanging their leaders, so I will not give the tenants more concessions. I have already lowered rents, and the reeve reports a calm village, so I will fine Walter Hobbe lightly for poaching to keep order without provoking anyone, and I will rule for myself on the petitions of Walter Bonde, John Gardiner and Christina Pain, s_
- s11 reeve August 1381 [llm]: Fine Gilbert Brewster's household lightly (6d) in the manor court for: Gilbert Brewster's household was caught poaching in the lord's park.; Fine Elias Miller's household lightly (6d) in the manor court for: Elias Miller's household was caught poaching in the lord's park.; Fine Elias Wright's household lightly (6d) in the manor court for: Elias Wright's household was caught poaching in the lord's park.
  _The rebels have dispersed and the king's justices are hanging their leaders, so I will not stir the tenants further by raising rents or labour service. Three men were taken poaching in my park, and I will fine each lightly so that order is kept and my dues are seen to be enforced, without provoking the village._
- s11 reeve September 1381 [llm]: Rule for the lord on petition #6 from Adam Sclatter's household.; Rule for the lord on petition #7 from William Gerard's household.; Rule for the lord on petition #8 from Margaret Smith's household.; Rule for the lord on petition #9 from Peter atte Brook's household.
  _My rents already stand below the customary rate, so these complaints that I raised them do not hold, and I will not let the court bend under them. A calm village is worth keeping, and I mean to show my tenants that the court's rulings stand._
- s11 reeve December 1381 [llm]: Set rents at 1.00 times the customary rate from the next quarter day (now 0.90).; Rule for the lord on petition #13 from Martin Walshe's household.
  _My rents stand well below the customary rate after the harvest was middling and grain is dear, so I will restore them to the customary level, which is no more than the custom allows. I will also hold for my own right against Martin Walshe's petition, since the court has already rejected his claim, and an open quarrel over it does nothing for order on the manor._
- s11 perfect March 1380 [llm]: Set rents at 1.10 times the customary rate from the next quarter day (now 1.00).
  _The manor is quiet, with no arrears, no petitions and no trouble reported, and my coffers hold 1095d. Wages are capped by statute and grain is dear, so a modest rent rise to 1.10 times the customary rate raises my income without provoking the tenants. I will not press labour service harder while the wage market is so tight._
- s11 perfect June 1380 [llm]: Rule for the lord on petition #1 from Nicholas Coke's household.; Rule for the lord on petition #2 from Margaret Smith's household.; Rule for the lord on petition #3 from Roger Herring's household.; Rule for the lord on petition #4 from Walter Bonde's household.
  _The village is only grumbling and no household is short of food, so I will keep my rents and service as they stand and not give ground. I will uphold my rights in the manor court on the four petitions against the rent rise, which protects my income and my standing with the court without any cost to my coffers._
- s11 perfect September 1380 [llm]: Rule for the lord on petition #5 from Ralph Benet's household.; Rule for the lord on petition #6 from Richard Fletcher's household.; Rule for the lord on petition #7 from Martin Walshe's household.; Rule for the lord on petition #8 from Geoffrey Swein's household.
  _The village is grumbling but not dangerous, and the rents are mine by custom and not open to question, so I will not lower them or give ground on the petitions. I will rule for the lord on all four rent petitions, keeping my income and my standing with the Crown while the harvest is good._
- s11 perfect December 1380 [llm]: Change nothing this quarter.
  _The village is calm, no one is short of food and there are no arrears, so I see no reason to disturb what is working. I will leave rents at 1.10 and labour service at 2 days, and keep the coffers growing without risking unrest before the year turns._
- s11 perfect March 1381 [llm]: Rule for the tenant on petition #9 from Nicholas Coke's household ("the manor court rejected an earlier petition").
  _The village is calm and my rents and labour service bring in what I need, so I will not touch either and risk stirring the discontented households. I will rule for Nicholas Coke's household on petition #9, a small concession that shows the court can still hear a tenant without costing me income._
- s11 perfect June 1381 [llm]: Pay 120d to secure the sheriff's and the king's justices' support against disorder for the coming year.
  _The village is calm for now, but the news of the Essex and Kent risings and the march on London frightens me, and I will not risk my rents or my demesne labour on a gamble. I will pay the 120d to secure the sheriff's and the king's justices' support against disorder, and leave rents and service as they stand so that I do not give my tenants a reason to rise._
- s11 perfect July 1381 [llm]: Fine Walter Hobbe's household lightly (6d) in the manor court for: Walter Hobbe's household was caught poaching in the lord's park.
  _The rising has been broken and the king's justices are hanging its leaders, so this is no time to ease my hold or let my tenants think they may take what they like. A light fine on Walter Hobbe's household for poaching in my park keeps the park respected and my income intact without giving the most discontented men a fresh cause for grievance. I will leave the rents and labour service as they stan_
- s11 perfect August 1381 [llm]: Fine Gilbert Brewster's household lightly (6d) in the manor court for: Gilbert Brewster's household was caught poaching in the lord's park.; Fine Elias Miller's household lightly (6d) in the manor court for: Elias Miller's household was caught poaching in the lord's park.; Fine Elias Wright's household lightly (6d) in the manor court for: Elias Wright's household was caught poaching in the lord's park.
  _The rebels are dispersed but the king's justices are still hanging men, and my name stands well with the sheriff only so long as my manor stays quiet. I will keep the rents where they are, since my income is what keeps me in good standing, and fine the three households caught poaching in my park lightly, so that the offence is punished without giving the village a fresh grievance._
- s11 perfect September 1381 [llm]: Make a public concession: lower rents by a tenth and remit one day of weekly labour service.
  _The village is grumbling but not desperate, and the king's justices are hanging rebels across the shires, so I will not let discontent turn into open defiance. A public concession that lowers rents by a tenth and remits one day of weekly labour service costs me some income, but it answers the grievances of Denise Long and the other complainants and shows the village I am reasonable, which is safer_
- s11 perfect December 1381 [llm]: Set rents at 1.10 times the customary rate from the next quarter day (now 1.00).; Rule for the lord on petition #10 from Walter Bonde's household.; Rule for the lord on petition #11 from Margaret Smith's household.
  _The village is calm and no household is short of food, so I can afford to press a little more income from the estate after the rebels were put down and the Crown is hanging ringleaders. I will raise rents to 1.10 of the customary rate, and I will uphold the manor court's earlier rejections on the petitions of Walter Bonde and Margaret Smith, so that order and my standing with the Crown are kept._
- s12 reeve March 1380 [llm]: Change nothing this quarter.
  _My ledgers show no arrears, no petitions and no matters of note, and my reeve has yet to report. I know nothing of my tenants' discontent, so I will not risk disturbing a peaceable manor by changing rents or labour this quarter. I will wait for the reeve's report before I act._
- s12 reeve June 1380 [llm]: Change nothing this quarter.
  _The reeve reports the village calm, no arrears, no petitions and no offences, and my coffers hold 1590d. There is no cause to alter rents or labour service, so I will change nothing this quarter and keep the customary order as it stands._
- s12 reeve September 1380 [llm]: Change nothing this quarter.
  _The reeve reports a calm village with no offences and no household short of food, and my coffers hold 2085d. The poor harvest is a reason to hold my hand, not to squeeze my tenants, so I will change nothing this quarter and keep the rents and labour service as they stand._
- s12 reeve December 1380 [llm]: Set rents at 1.10 times the customary rate from the next quarter day (now 1.00).; Fine Nicholas atte Brook's household lightly (6d) in the manor court for: Nicholas atte Brook's household was caught poaching in the lord's park.
  _The harvest was poor and grain is dear, but the reeve reports the village calm and no household short of food, so I will raise rents modestly to 1.10 times the customary rate to protect my income. I will also fine Nicholas atte Brook's household lightly for poaching in my park, so that the offence is punished without pushing a struggling family too hard._
- s12 reeve March 1381 [llm]: Make a public concession: lower rents by a tenth and remit one day of weekly labour service.
  _Seven of my tenants have petitioned the court that I raised the rents, and the reeve reports the village calm but I would rather not have that grievance fester. A public concession lowering rents by a tenth and remitting one day of weekly service keeps my income reasonably sound while showing my tenants I listen to them._
- s12 reeve June 1381 [llm]: Make a public concession: lower rents by a tenth and remit one day of weekly labour service.; Pay 120d to secure the sheriff's and the king's justices' support against disorder for the coming year.
  _News of the rising in Essex and Kent has reached Wynmere, and with Hobbe's holding empty and three households unable to pay, I cannot risk my tenants turning on me. A public concession to lower rents by a tenth and remit a day's service should calm the commons, and 120d from my coffers buys the sheriff's and the justices' support against disorder, which I can well afford._
- s12 reeve July 1381 [llm]: Rule for the lord on petition #1 from Robert Sawyer's household.; Fine Christina Dyer's household lightly (6d) in the manor court for: Christina Dyer's household was caught poaching in the lord's park.; Fine Adam Thatcher's household lightly (6d) in the manor court for: Adam Thatcher's household was caught poaching in the lord's park.; Fine Alan Miller's household lightly (6d) in the manor court for: Alan Miller's household was caught poaching in the lord's park.
  _My rents were lowered and my service remitted this spring, so the claim that I raised them is false, and I will rule so on Robert Sawyer's petition. The poachers in my park need correction, but after the troubles in the shires I will fine each household lightly rather than drive them to the rebels' side._
- s12 reeve August 1381 [llm]: Set rents at 1.00 times the customary rate from the next quarter day (now 0.90).; Rule for the lord on petition #2 from Maud Bonde's household.; Rule for the lord on petition #3 from Roger Shepherd's household.; Fine Laurence Pain's household lightly (6d) in the manor court for: Laurence Pain's household was caught poaching in the lord's park.
  _The harvest is good and the rebels are broken, so I will restore rents to the customary rate to recover my income, and I will reject the tenants' claims that I raised rents when I in fact lowered them. Laurence Pain's poaching gets a light fine, as my other tenants received, so that the village sees justice applied evenly and not cruelly._
- s12 reeve September 1381 [llm]: Make a public concession: lower rents by a tenth and remit one day of weekly labour service.
  _My reeve says the village is grumbling, and with the harvest good I can afford a small public gesture that quiets them without touching my rents as a whole. A tenth off the rents and a remitted day of service will show the tenants I listen, and it costs me less than a rising disorder on my manor would._
- s12 reeve December 1381 [llm]: Rule for the lord on petition #4 from Martin Brewster's household.; Rule for the lord on petition #5 from Amice Hobbe's household.; Rule for the lord on petition #6 from Roger Bolt's household.; Rule for the lord on petition #7 from Adam Thatcher's household.
  _I lowered the rents in September and the village has been calm since, so these petitions about rent rises no longer hold, and I will not reopen the rents or the labour service while my coffers and the manor's order both need steadying. I will rule for myself on petitions 4 to 7 and leave Gilbert Ward's rough talk unpunished for now, since a fine would only deepen the arrears he already owes._
- s12 perfect March 1380 [llm]: Change nothing this quarter.
  _My coffers hold 1095d, my tenants owe no arrears and no petitions or complaints have come before the court, and I have heard of no disorder on the manor. With the king's statute holding wages down and grain at 7.0d, my present rents and service bring in what I need, so I will change nothing this quarter and keep watch on the village until a report reaches me._
- s12 perfect June 1380 [llm]: Set rents at 1.10 times the customary rate from the next quarter day (now 1.00).
  _The village is calm and nobody is in arrears, so this is the safe time to take a little more income: I will raise rents by a tenth. I leave labour service at two days, since the discontented households would feel a heavier burden and I do not want to stir them._
- s12 perfect September 1380 [llm]: Set rents at 1.00 times the customary rate from the next quarter day (now 1.10).; Rule for the lord on petition #1 from Nicholas atte Brook's household.
  _The harvest was poor and grain is dear, so I will set rents back to the customary rate to ease my tenants' burden while keeping my income steady. I will uphold my right to the rent raise on Nicholas atte Brook's petition, so that the manor court does not appear to yield to every complaint._
- s12 perfect December 1380 [llm]: Rule for the lord on petition #2 from Philip Brown's household.; Rule for the lord on petition #3 from Gilbert Ward's household.
  _The village is calm and the harvest is poor, so I will not cut rents or service and lose income I need. I will uphold the manor court's view on Philip Brown's and Gilbert Ward's petitions, which keeps the court's authority and my standing with my peers, while I watch the most discontented households._
- s12 perfect March 1381 [llm]: Rule for the lord on petition #4 from Christina Dyer's household.; Rule for the lord on petition #5 from Alan Hayward's household.; Rule for the lord on petition #6 from Laurence Gardiner's household.; Rule for the lord on petition #7 from Martin Brewster's household.
  _The village is calm, no household is short of food, and there are no arrears, so I will not disturb my rents or service. The manor court has found for me in past petitions, and I will continue that course by ruling for the lord on the four pending petitions, keeping my income and the order of the manor intact._
- s12 perfect June 1381 [llm]: Make a public concession: lower rents by a tenth and remit one day of weekly labour service.; Pay 120d to secure the sheriff's and the king's justices' support against disorder for the coming year.; Rule for the tenant on petition #11 from John Mason's household ("the lord raised the rents").
  _The commons of Essex and Kent are up and marching on London, and my own villeins are grumbling with Gilbert Ward and Martin Brewster most restless, so I will cut rents by a tenth and remit a day of labour service to show good faith. I will also pay 120d for the sheriff's and the justices' support, and rule for John Mason's household on his petition so that no one can say my court closed its ears._
- s12 perfect July 1381 [llm]: Fine Christina Dyer's household lightly (6d) in the manor court for: Christina Dyer's household was caught poaching in the lord's park.; Fine Adam Thatcher's household lightly (6d) in the manor court for: Adam Thatcher's household was caught poaching in the lord's park.; Fine Alan Miller's household lightly (6d) in the manor court for: Alan Miller's household was caught poaching in the lord's park.
  _The rebels have dispersed and the justices are hanging their leaders, so I need no more concessions; I will keep my rents where they are and not stir Gilbert Ward and the others further. Three households were caught in my park, so I fine each lightly at 6d, which restores order and brings in a little income without provoking the village._
- s12 perfect August 1381 [llm]: Fine Laurence Pain's household lightly (6d) in the manor court for: Laurence Pain's household was caught poaching in the lord's park.
  _The village is calm, but the rebels were only just crushed and Gilbert Ward's household is seething, so I will not raise rents or labour now and risk a fresh rising. I will fine Laurence Pain's household lightly for poaching, which keeps the manor court's authority without provoking anyone._
- s12 perfect September 1381 [llm]: Set rents at 1.00 times the customary rate from the next quarter day (now 0.90).; Rule for the lord on petition #8 from Reginald Pecche's household.; Rule for the lord on petition #9 from Felicia Tanner's household.
  _The village is calm and the harvest was good, so tenants can bear a modest rise to the customary rate, which restores some of my income without pushing the village toward trouble. The petitions claim I raised rents when the ledger shows they stand below the customary rate, so I rule for my own position on those, while I keep the increase small because Gilbert Ward is already dangerously discontent_
- s12 perfect December 1381 [llm]: Make a public concession: lower rents by a tenth and remit one day of weekly labour service.
  _The village is calm, but Gilbert Ward's household is badly discontented and a dozen petitions complain of my rent rises, so a public concession will cool the grievance and protect my standing with the village and the Crown. I give up a tenth of rent and one day of service to buy that peace, and I will keep the rents otherwise unchanged._
- s13 reeve March 1380 [llm]: Set rents at 1.10 times the customary rate from the next quarter day (now 1.00).
  _My ledgers show no arrears, no petitions and no reeve report, so I have no sign of trouble on the manor. Grain fetches 7.0d a bushel and I hold 1095d, so I will raise rents by a tenth from the next quarter day to bring in more income, and I will watch the reeve closely for any sign that tenants cannot bear it._
- s13 reeve June 1380 [llm]: Rule for the lord on petition #1 from Laurence Hulle's household.; Rule for the lord on petition #2 from Alan Sawyer's household.; Rule for the lord on petition #3 from Richard Skinner's household.; Rule for the lord on petition #4 from Walter Herring's household.
  _My rents stand at the customary rate and the reeve reports the village calm, with no offences and no households short of food, so I will not reopen the March grievance over rents. I will rule in my own favour on the first four petitions, keeping my income and the court's order, and I will watch for any trouble before making further concessions._
- s13 reeve September 1380 [llm]: Make a public concession: lower rents by a tenth and remit one day of weekly labour service.; Fine Walter Thatcher's household lightly (6d) in the manor court for: Walter Thatcher's household was caught stealing 1 bushels from Rose Pain's household.
  _The harvest failed and my tenants are grumbling, so a public concession will quiet the village and keep the peace without a costly rule against the court. I will also fine Walter Thatcher lightly for the stolen bushel, so the theft is punished but my manor is not seen as harsh in a bad year._
- s13 reeve December 1380 [llm]: Change nothing this quarter.
  _The harvest was poor and grain is dear, but my reeve reports the village calm and no household short of food, and I already lowered the rents and service in September. I will change nothing this quarter, keep my income steady, and avoid stirring fresh grievance while the petitions are heard._
- s13 reeve March 1381 [llm]: Rule for the lord on petition #5 from Margaret Walshe's household.; Rule for the lord on petition #6 from Alan Gardiner's household.; Rule for the lord on petition #7 from Martin Baker's household.; Rule for the lord on petition #8 from Alan Brown's household.
  _My records show I lowered the rents and remitted a day of service last September, so the petitions claiming I raised them are false, and I will rule for my own right on each. My reeve reports the village calm, and I will keep the rents and services as they stand to protect my income and order._
- s13 reeve June 1381 [llm]: Make a public concession: lower rents by a tenth and remit one day of weekly labour service.; Pay 120d to secure the sheriff's and the king's justices' support against disorder for the coming year.
  _The commons of Essex and Kent are burning manor records and marching on London, and my own tenants are falling further into arrears and short of food. I will lower the rents and remit a day of labour service to quiet the village, and pay the 120d for the sheriff's and justices' support so that my court rolls and my manor are kept in order._
- s13 reeve July 1381 [llm]: Rule for the lord on petition #9 from Adam Bonde's household.; Rule for the lord on petition #10 from Geoffrey Smith's household.; Rule for the lord on petition #11 from Martin atte Wode's household.; Rule for the lord on petition #12 from Henry Fletcher's household.
  _The village is calm and the rebels are broken, so I will not stir it again with new rents, service or fines on households that already cannot pay. The petitions claim I raised rents, which I did not; I lowered them in June, so I rule for myself on each._
- s13 reeve August 1381 [llm]: Set rents at 1.00 times the customary rate from the next quarter day (now 0.90).; Fine Osbert Wright's household heavily (24d) in the manor court for: Osbert Wright's household was caught poaching in the lord's park.; Rule for the lord on petition #16 from Martin atte Wode's household.
  _The rebels are scattered and the justices are hanging their leaders, so I can afford to restore rents to the full customary rate. The harvest is poor and some households are short of food, so I will not squeeze the arrears-bound tenants further. I will make an example of Osbert Wright, who poached in my park a second time, and reject Martin atte Wode's petition as the court has before._
- s13 reeve September 1381 [llm]: Rule for the tenant on petition #13 from Richard Skinner's household ("the manor court rejected an earlier petition").; Rule for the tenant on petition #15 from Margaret Walshe's household ("the manor court rejected an earlier petition").; Fine Osbert Wright's household lightly (6d) in the manor court for: Osbert Wright's household was caught poaching in the lord's park.
  _The village is grumbling and my rents are already at the customary rate, so I will not raise them further. I will grant the tenants on the two petitions the court previously turned away, which costs me little and calms the mood, and I will fine Osbert Wright's household lightly for poaching in my park so the offence is seen to be punished._
- s13 reeve December 1381 [llm]: Rule for the lord on petition #14 from Alan Brown's household.; Fine Alan Gardiner's household lightly (6d) in the manor court for: Alan Gardiner's household could pay only 0d of its 15d rent; arrears now 30d.
  _The village is calm and my rents are already at the customary rate, so the complaints about raised rents have no ground; I will rule for myself on Alan Brown's old petition so it is not reopened. Alan Gardiner has let 30d of rent go unpaid, and a light fine of 6d should press him to pay without driving him deeper into debt._
- s13 perfect March 1380 [llm]: Change nothing this quarter.
  _The manor is quiet, with no arrears, no petitions and no reported trouble, and my rents and labour service already stand at the customary level. I will not stir my tenants or spend my coin on a bribe for protection when nothing threatens order. I will keep the ledger as it is and watch the village through the coming quarter._
- s13 perfect June 1380 [llm]: Fine Laurence Hulle's household lightly (6d) in the manor court for: Laurence Hulle's household was caught poaching in the lord's park.; Set rents at 1.10 times the customary rate from the next quarter day (now 1.00).
  _The village is calm and the only offence is Laurence Hulle's poaching, so a light fine in the manor court will mark the lord's authority without provoking anyone. I will also raise rents to 1.10 times the customary rate, since my coffers and my standing with the Crown depend on income, and the discontent is far below the danger mark._
- s13 perfect September 1380 [llm]: Set rents at 1.00 times the customary rate from the next quarter day (now 1.10).; Fine Walter Thatcher's household lightly (6d) in the manor court for: Walter Thatcher's household was caught stealing 1 bushels from Rose Pain's household.
  _The village is calm, but the harvest was poor and seven households have petitioned against my rents, so I will bring them back to the customary rate to ease the grievance without giving up my standing. I will also fine Walter Thatcher lightly for stealing from Rose Pain, so that the court keeps order among the tenants themselves._
- s13 perfect December 1380 [llm]: Change nothing this quarter.
  _The village is calm, no household is short of food, and the harvest was poor, so I will not stir up fresh grievance by changing rents or services now. The old petitions about past rent rises need not be reopened this quarter, and I will keep watch on Walter Thatcher's household and the poaching._
- s13 perfect March 1381 [llm]: Rule for the lord on petition #1 from Alan Brown's household.; Rule for the lord on petition #2 from Adam Bonde's household.; Rule for the lord on petition #3 from Richard Skinner's household.; Rule for the lord on petition #4 from Margaret Walshe's household.
  _My rents stand at the customary rate and I have not raised them, so these petitions rest on a false complaint and I will rule for myself on each. The village is calm, so I will hold my income and my authority without new charges or payments._
- s13 perfect June 1381 [llm]: Make a public concession: lower rents by a tenth and remit one day of weekly labour service.; Pay 120d to secure the sheriff's and the king's justices' support against disorder for the coming year.
  _The commons are rising in Essex and Kent and the village is already grumbling, so I will make a public concession, lowering rents by a tenth and remitting one day of labour service, before our own tenants follow that example. I will also pay the sheriff and the king's justices for their support, since my standing with the Crown and the peace of my manor matter more to me than the coin._
- s13 perfect July 1381 [llm]: Rule for the lord on petition #5 from Henry Fletcher's household.; Rule for the lord on petition #6 from Henry Gerard's household.; Rule for the lord on petition #7 from Reginald Fuller's household.; Rule for the lord on petition #8 from Laurence Hulle's household.
  _The rebels are dispersed and the justices are hanging their leaders, but the village is still grumbling and four households are short of food, so I will not raise rents or labour now. My ledger shows I lowered the rents in June, so I rule for myself on the four petitions that say I raised them._
- s13 perfect August 1381 [llm]: Rule for the tenant on petition #9 from Alan Brown's household ("the manor court rejected an earlier petition").; Rule for the tenant on petition #12 from Richard Skinner's household ("the manor court rejected an earlier petition").; Fine Rose Pain's household lightly (6d) in the manor court for: Rose Pain's household was caught poaching in the lord's park.
  _The rebels have scattered and the king's justices are hanging ringleaders, so I will not press rents or service on a grumbling village while Thomas Godwin and Alan Gardiner are already at the edge. I will let two rejected petitions be heard in the tenants' favour, and fine Rose Pain's household lightly for poaching to keep order without pushing the poor into debt._
- s13 perfect September 1381 [llm]: Rule for the tenant on petition #10 from Margaret Walshe's household ("the manor court rejected an earlier petition").; Rule for the tenant on petition #14 from Laurence Hulle's household ("the manor court rejected an earlier petition").; Fine Osbert Wright's household lightly (6d) in the manor court for: Osbert Wright's household was caught poaching in the lord's park.
  _The village is grumbling but not yet dangerous, and I will not squeeze Alan Gardiner or Thomas Godwin further while they cannot pay what they owe. I will let the two households whose earlier petitions were thrown out have a hearing that goes their way, and I will fine Osbert Wright lightly for poaching in my park so the rule still stands._
- s13 perfect December 1381 [llm]: Fine Alan Gardiner's household lightly (6d) in the manor court for: Alan Gardiner's household refused to pay its 14d rent at Christmas.; Fine Osbert Wright's household lightly (6d) in the manor court for: Osbert Wright's household was caught poaching in the lord's park.; Fine Walter Herring's household lightly (6d) in the manor court for: Walter Herring's household was caught poaching in the lord's park.; Rule for the tenant on petition #11 from Adam Bonde's household ("the manor court rejected an earlier petition").
  _Alan Gardiner's household is the danger here: it has openly refused its Christmas rent, so I will fine it lightly for that refusal and keep rents where they are rather than provoke the village further. Poaching in my park cannot go unpunished, so Osbert Wright and Walter Herring each get a light fine. I will rule for the tenant on Adam Bonde's petition, since the earlier rejection gives me no reas_
