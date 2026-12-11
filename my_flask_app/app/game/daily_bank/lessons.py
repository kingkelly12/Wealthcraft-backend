"""
The lessons behind the Daily Money Question, and the life events that make each one happen to you.

A question teaches a lesson in 30 seconds; a life event makes the player live it, with consequences
for their job, money, home, family or credit. Every question belongs to exactly one lesson, and every
lesson names at least one event (by title) that teaches it in the game. tests/test_daily_question.py
checks both, and that every event named exists in scripts/events (or the seeded events).

When you add questions, put each in a lesson. A lesson no event covers needs a new event: write one
in scripts/events/story/ and add its title here.
"""

LESSONS = {
    # --- Spending & lifestyle -----------------------------------------------------------------------
    'plan_before_shopping': {
        'questions': ['spend_xmas_plan', 'spend_24h_rule', 'spend_impulse_triggers', 'mind_tired_shopping', 'mind_fomo', 'mind_retail_therapy'],
        'events': ['Live Shopping Trap', 'Abandoned Cart'],
    },
    'sales_and_anchoring': {
        'questions': ['spend_unplanned_sale', 'spend_was_price', 'mind_framing'],
        'events': ['Black Friday Price Check', 'The Store Card'],
    },
    'small_spends_add_up': {
        'questions': ['spend_daily_snacks', 'spend_delivery_markup', 'budget_small_leaks', 'budget_mystery_spend',
                      'save_one_takeaway', 'fam_treat_friday', 'budget_weekly_topup', 'save_three_a_day'],
        'events': ['Matcha Era', 'Payday Takeaway', 'The Banking App Notification'],
    },
    'cost_per_use': {
        'questions': ['spend_cost_per_use', 'spend_extended_warranty', 'spend_unit_price', 'spend_bulk_rice'],
        'events': ['Extended Warranty', 'The Bulk Buy', 'School Shoes Again'],
    },
    'depreciation': {
        'questions': ['spend_car_monthly', 'spend_fastest_depreciation', 'spend_phone_monthly'],
        'events': ['The Phone Upgrade Offer', 'The Car Upgrade', 'Your Net Worth Is Negative'],
    },
    'car_running_costs': {
        'questions': ['spend_car_running'],
        'events': ['The Car Service', 'The Fuel Price Jump', 'The Insurance Renewal'],
    },
    'lifestyle_creep': {
        'questions': ['spend_lifestyle_creep', 'mind_keeping_up', 'plan_lifestyle_upgrade', 'house_bigger_costs', 'mind_social_media'],
        'events': ['Payday Flex', 'The Expensive Taste', 'The Dream Apartment'],
    },
    'subscriptions': {
        'questions': ['spend_subscriptions', 'spend_free_trial', 'mind_status_quo'],
        'events': ['The Phantom Subscription', 'The Mystery $12.99'],
    },
    'pay_later_plans': {
        'questions': ['spend_hire_purchase', 'borrow_processing_fee'],
        'events': ['Buy Now, Pay Later', 'The Stacked Pay-Later Plans', 'The Hire Purchase TV'],
    },
    'needs_and_wants': {
        'questions': ['spend_want_or_need', 'fam_real_emergency'],
        'events': ['The Payday Splurge', 'Five Goals, One Paycheck'],
    },
    'hidden_costs': {
        'questions': ['spend_night_out'],
        'events': ['Hidden Fees Festival', 'Sending Money to a Cousin Abroad'],
    },
    'social_spending': {
        'questions': ['spend_friends_restaurant', 'fam_friends_trip'],
        'events': ['The Group Chat Split Bill', 'Too Many Birthday Dinners', 'The Bali Group Trip'],
    },
    'cards_feel_painless': {
        'questions': ['spend_cashless'],
        'events': ['The Tap-to-Pay Weekend'],
    },
    'consumer_rights': {
        'questions': ['spend_faulty_item'],
        'events': ['The Blender That Died'],
    },
    'sunk_cost': {
        'questions': ['mind_sunk_cost'],
        'events': ['The Gym Contract', 'Trainer Brad Checks In'],
    },
    'present_bias': {
        'questions': ['mind_present_bias'],
        'events': ['Start Saving Next Month', 'A Letter From Future You'],
    },
    'money_skills_are_learned': {
        'questions': ['mind_bad_with_money'],
        'events': ['"I\'m Just Bad With Money"'],
    },

    # --- Saving, banking, work and tax (Budgeting & cash flow) --------------------------------------
    'sinking_funds': {
        'questions': ['save_next_december', 'save_sinking_fund', 'budget_yearly_costs', 'fam_sibling_fees',
                      'plan_laptop_goal', 'save_goal_months', 'save_specific_goal'],
        'events': ['School Fees Are Due', 'The Bali Bill'],
    },
    'pay_yourself_first': {
        'questions': ['save_pay_yourself_first', 'save_automatic', 'mind_defaults', 'save_round_up', 'save_ten_percent', 'save_rate'],
        'events': ['The Payday Checklist', 'Start Saving Next Month'],
    },
    'emergency_fund': {
        'questions': ['save_emergency_where', 'save_separate_account', 'save_short_term_where', 'plan_medium_goal'],
        'events': ['The Emergency Fund Test', 'All Your Money Is in a Plot'],
    },
    'idle_cash_loses_value': {
        'questions': ['save_cash_at_home', 'save_idle_money', 'inv_why_invest'],
        'events': ['The Money Market Fund', 'Your Savings Shrank'],
    },
    'windfalls': {
        'questions': ['save_windfall', 'mind_windfall', 'mind_mental_accounting'],
        'events': ['The Bonus', 'The Inheritance', 'The $2,000 Bonus'],
    },
    'saving_together': {
        'questions': ['save_rosca', 'save_52_week', 'mind_commitment', 'mind_small_wins'],
        'events': ['The Chama Meeting'],
    },
    'safe_licensed_banks': {
        'questions': ['save_deposit_insurance', 'bank_licensed', 'bank_online_rates'],
        'events': ['The App Paying 20%', 'Paradise Is Under Maintenance'],
    },
    'save_the_raise': {
        'questions': ['save_half_the_raise'],
        'events': ['Asking for a Raise', 'The Tax Bracket Myth'],
    },
    'start_early': {
        'questions': ['save_start_early', 'int_start_early', 'plan_retirement_start', 'plan_working_years'],
        'events': ['Life Will Calm Down Soon', 'The Retirement Plan'],
    },
    'fixed_deposits': {
        'questions': ['save_fixed_deposit', 'int_fixed_deposit_six_months'],
        'events': ["The Bank's Fixed Deposit", 'The Government Bill'],
    },
    'irregular_income': {
        'questions': ['save_irregular_income'],
        'events': ['Going Freelance', 'The Gig While You Search', 'The Commission-Only Gig'],
    },
    'budget_basics': {
        'questions': ['budget_plan_january', 'budget_50_30_20', 'budget_zero_based', 'budget_first_step', 'budget_variable_cost',
                      'budget_envelopes', 'budget_left_over', 'budget_needs_amount', 'budget_review', 'budget_when_plan',
                      'budget_goals', 'budget_fun_money', 'budget_buffer', 'budget_overspent'],
        'events': ['Delulu Is the Solulu', 'Loud Budgeting', 'The Bank Balance Mystery'],
    },
    'supporting_family': {
        'questions': ['budget_family_support', 'fam_support_family', 'fam_giving_budget', 'fam_parents_retirement'],
        'events': ['Black Tax', '"You\'re the One With a Job"'],
    },
    'payday_gap': {
        'questions': ['budget_pay_gap'],
        'events': ['The Rent Is Late', 'The Payday Loan'],
    },
    'income_drop': {
        'questions': ['budget_income_drop', 'fam_job_loss'],
        'events': ['Overtime Dries Up'],
    },
    'rent_share_of_pay': {
        'questions': ['budget_rent_share', 'house_rent_share'],
        'events': ['The Dream Apartment', 'Living by the Pool'],
    },
    'spending_more_than_you_earn': {
        'questions': ['budget_deficit'],
        'events': ['The Bank Balance Mystery', 'Living by the Pool'],
    },
    'roommates': {
        'questions': ['budget_roommate_bills', 'house_roommate_saving'],
        'events': ['The Roommate Who Stopped Paying'],
    },
    'business_profit': {
        'questions': ['hustle_cake_profit', 'hustle_markup', 'hustle_profit_revenue', 'hustle_break_even',
                      'hustle_discount_margin', 'hustle_real_income'],
        'events': ['The Cupcake Empire'],
    },
    'real_hourly_pay': {
        'questions': ['hustle_real_hourly', 'hustle_commute_offer', 'hustle_freelance_costs', 'house_location_fares'],
        'events': ['The Long Commute', 'The Weekend Gig'],
    },
    'negotiating_pay': {
        'questions': ['hustle_negotiate', 'mind_anchor_salary', 'hustle_raise_now_later'],
        'events': ['The Salary Negotiation Offer', 'Asking for a Raise'],
    },
    'business_records': {
        'questions': ['hustle_separate_money', 'hustle_simplest_records', 'hustle_business_account'],
        'events': ['The Shoebox Accounts'],
    },
    'business_cash_flow': {
        'questions': ['hustle_deposit', 'hustle_selling_on_credit', 'hustle_cash_flow', 'hustle_stock'],
        'events': ["The Client Who Won't Pay"],
    },
    'side_income_tax': {
        'questions': ['hustle_tax'],
        'events': ['The Side Hustle Tax Letter', 'The Second Tax Letter'],
    },
    'savings_before_quitting': {
        'questions': ['hustle_before_quitting'],
        'events': ['The Toxic Job Breaks You'],
    },
    'commission_only': {
        'questions': ['hustle_commission_only'],
        'events': ['The Commission-Only Gig'],
    },
    'whole_job_offer': {
        'questions': ['hustle_compare_offers', 'ins_employer_cover'],
        'events': ["The Job Offer You Didn't Apply For", 'Medical Cover for the Family'],
    },
    'one_big_client': {
        'questions': ['hustle_one_client'],
        'events': ["The Client Who Won't Pay"],
    },
    'bank_fees': {
        'questions': ['bank_monthly_fees', 'bank_atm_fees', 'bank_fee_list'],
        'events': ['The Bank Account Fees', 'The Sneaky Fee'],
    },
    'statements_and_receipts': {
        'questions': ['bank_statement_check', 'bank_statement_proof', 'bank_keep_receipt'],
        'events': ['The Mystery $12.99', 'The Blender That Died'],
    },
    'kinds_of_account': {
        'questions': ['bank_savings_account', 'bank_debit_vs_credit', 'bank_standing_order', 'bank_wallet_savings',
                      'bank_lending_spread', 'bank_interest_tax'],
        'events': ['The Joint Account', 'The Forgotten Account'],
    },
    'sending_money_abroad': {
        'questions': ['bank_transfer_abroad'],
        'events': ['Sending Money to a Cousin Abroad'],
    },
    'dormant_accounts': {
        'questions': ['bank_dormant'],
        'events': ['The Forgotten Account'],
    },
    'credit_unions': {
        'questions': ['bank_credit_union'],
        'events': ['The SACCO Shares'],
    },
    'payslip': {
        'questions': ['tax_gross_net', 'tax_withholding', 'tax_net_pay', 'tax_unknown_deduction', 'tax_health_deduction',
                      'tax_social_security', 'tax_pension_deduction', 'tax_allowance', 'tax_benefits'],
        'events': ['The Missed Payslip'],
    },
    'tax_returns': {
        'questions': ['tax_keep_records', 'tax_refund', 'tax_year_summary', 'tax_file_online', 'tax_late_filing'],
        'events': ['Tax Deadline Eve'],
    },
    'raises_and_tax_bands': {
        'questions': ['tax_progressive', 'tax_raise_percent', 'tax_bonus', 'tax_hourly'],
        'events': ['The Tax Bracket Myth'],
    },
    'pensions': {
        'questions': ['tax_pension_relief', 'plan_pension_employer', 'plan_state_pension'],
        'events': ['The Retirement Email', 'Saving for Retirement'],
    },
    'sales_tax': {
        'questions': ['tax_sales_tax'],
        'events': ['The Price at the Till'],
    },
    'tax_on_interest': {
        'questions': ['tax_interest_withheld'],
        'events': ['Your Interest Got Taxed'],
    },

    # --- Credit & debt ------------------------------------------------------------------------------
    'overdrafts_and_quick_loans': {
        'questions': ['borrow_overdraft_daily', 'int_daily_charge', 'bank_overdraft', 'borrow_app_loan_yearly'],
        'events': ['The Loan App Advert', 'The Payday Loan'],
    },
    'borrowing_for_holidays': {
        'questions': ['borrow_holiday_loan'],
        'events': ['The Bali Group Trip', 'The Bali Bill'],
    },
    'good_and_bad_debt': {
        'questions': ['borrow_good_debt', 'hustle_course_payback'],
        'events': ['The Student Loan Statement', 'The Bali Group Trip'],
    },
    'minimum_payments': {
        'questions': ['borrow_minimum_payment', 'int_card_month', 'int_store_card'],
        'events': ['The Minimum Payment Trap', 'Your First Credit Card'],
    },
    'co_signing': {
        'questions': ['borrow_cosign', 'credit_cosigner_risk'],
        'events': ['The Guarantor Ask', "The Friend's Rent Guarantor"],
    },
    'paying_off_debt': {
        'questions': ['borrow_avalanche', 'borrow_snowball', 'int_pay_debt_with_savings', 'plan_debt_free_date'],
        'events': ['The Debt Snowball', 'The Debt-Free Pledge'],
    },
    'total_cost_of_a_loan': {
        'questions': ['borrow_longer_term', 'borrow_first_question', 'borrow_total_interest', 'borrow_wedding_loan',
                      'bank_apr', 'borrow_compare_rate', 'int_cheapest_rate', 'int_monthly_rate'],
        'events': ['The Wedding Loan Offer', "The 10% Loan That Isn't"],
    },
    'debt_spiral': {
        'questions': ['borrow_spiral', 'borrow_warning_sign', 'borrow_debt_to_income'],
        'events': ['The Loan App Spiral', 'The Consolidation Loan'],
    },
    'student_loans': {
        'questions': ['borrow_student_loan', 'credit_student_loans'],
        'events': ['The Student Loan Statement', 'The Student Loan Restructure', 'Loan Forgiveness Rumour'],
    },
    'secured_loans': {
        'questions': ['borrow_title_loan', 'borrow_secured_cheaper'],
        'events': ['The Car Logbook Loan', 'The Car Loan Letter'],
    },
    'lending_to_people_you_know': {
        'questions': ['borrow_lend_friend', 'borrow_peer_loan', 'fam_relative_repeat'],
        'events': ['The Friend Who Owes You', 'The Overdue Friend Loan', 'The Coworker Asks to Borrow Money'],
    },
    'pre_approved_offers': {
        'questions': ['borrow_pre_approved'],
        'events': ['Credit Limit Raised', 'The Loan With a Fee First'],
    },
    'early_repayment': {
        'questions': ['borrow_early_repayment'],
        'events': ['The $2,000 Bonus'],
    },
    'flat_and_reducing_rates': {
        'questions': ['int_flat_rate', 'int_reducing_balance'],
        'events': ["The 10% Loan That Isn't"],
    },
    'compound_interest': {
        'questions': ['int_simple', 'int_compound_meaning', 'int_monthly_to_yearly', 'int_compounding_frequency',
                      'int_grow_three_years', 'int_savings_month', 'int_half_percent_month', 'inv_compound_two_years'],
        'events': ['Life Will Calm Down Soon', 'The Compound Interest Chart'],
    },
    'doubling_rule_of_72': {
        'questions': ['int_rule_72', 'int_debt_doubles', 'int_doubling_six', 'plan_prices_double', 'int_works_against'],
        'events': ["Uncle's Rule of 72"],
    },
    'inflation_and_real_returns': {
        'questions': ['int_real_return', 'tax_real_raise', 'plan_inflation_goal', 'int_time_value'],
        'events': ['Your Savings Shrank'],
    },
    'interest_rates_rise': {
        'questions': ['int_rates_rise'],
        'events': ['The Rate Rise'],
    },
    'credit_reports': {
        'questions': ['credit_bureau_role', 'credit_positive_info', 'credit_check_own', 'credit_unknown_loan',
                      'credit_check_often', 'credit_score_meaning', 'credit_rejected'],
        'events': ['Checking Your Credit Report', 'Listed with the Credit Bureau'],
    },
    'building_credit': {
        'questions': ['credit_build_record', 'credit_no_history', 'credit_limit_use', 'credit_card_full',
                      'credit_good_record_benefit', 'credit_different_rates'],
        'events': ['The Credit Score Glow-Up', 'Your First Credit Card'],
    },
    'defaults_and_settling': {
        'questions': ['credit_small_default', 'credit_default_meaning', 'credit_late_repeatedly', 'credit_clearance', 'credit_settlement'],
        'events': ['The Bad Debt Sale', 'Listed with the Credit Bureau'],
    },
    'too_many_applications': {
        'questions': ['credit_many_applications'],
        'events': ['The Rejected Loan'],
    },
    'debt_collectors': {
        'questions': ['credit_debt_shaming'],
        'events': ["The Debt Collector's Calls", 'The Debt Collector Called Your Mum'],
    },

    # --- Investing ----------------------------------------------------------------------------------
    'funds': {
        'questions': ['inv_mutual_fund', 'inv_index_fund', 'inv_etf', 'inv_mmf_how', 'inv_fees', 'inv_regular_amount'],
        'events': ['The Index Fund Explainer', 'The Money Market Fund'],
    },
    'shares_and_dividends': {
        'questions': ['inv_shares_meaning', 'inv_dividend', 'inv_stock_exchange', 'inv_brokerage_account'],
        'events': ['The Fractional Shares App', 'The SACCO Dividend'],
    },
    'bonds_and_bills': {
        'questions': ['inv_tbills', 'inv_bond', 'inv_gov_bond_risk'],
        'events': ['The Government Bill', 'The Bill Matures'],
    },
    'risk_and_patience': {
        'questions': ['inv_risk_return', 'inv_time_horizon', 'inv_panic_sell', 'inv_past_performance',
                      'mind_loss_aversion', 'mind_overconfidence', 'mind_confirmation_bias', 'mind_herd'],
        'events': ['Markets in Chaos', 'Markets Soar'],
    },
    'crypto': {
        'questions': ['inv_crypto'],
        'events': ['The Meme Coin Group Chat', "The Friend's Crypto Tip", 'Crypto Bro at Dinner'],
    },
    'property_and_liquidity': {
        'questions': ['inv_land_liquidity', 'house_land_tradeoff', 'inv_reit', 'bank_liquidity'],
        'events': ['All Your Money Is in a Plot'],
    },
    'order_of_money_steps': {
        'questions': ['inv_before_investing', 'plan_order'],
        'events': ['Five Goals, One Paycheck'],
    },
    'investing_in_a_friends_business': {
        'questions': ['inv_friend_business'],
        'events': ["The Friend's Business Launch"],
    },
    'net_worth': {
        'questions': ['plan_net_worth', 'plan_net_worth_track', 'plan_asset_or_liability', 'plan_fin_independence'],
        'events': ['Your Net Worth Is Negative'],
    },
    'goals': {
        'questions': ['plan_new_year_goal', 'plan_priorities', 'plan_review', 'plan_long_term'],
        'events': ["The New Year's Resolution App", 'Eleven Resolutions'],
    },
    'retirement_needs': {
        'questions': ['plan_retirement_math'],
        'events': ['The Retirement Plan', 'Saving for Retirement'],
    },
    'earning_power': {
        'questions': ['plan_earning_power'],
        'events': ['The Training Budget', 'The Career Change Course'],
    },

    # --- Housing ------------------------------------------------------------------------------------
    'moving_in': {
        'questions': ['house_move_in_cost', 'house_deposit_back', 'house_lease_check'],
        'events': ["Two Months' Deposit", 'The Inventory Check'],
    },
    'rent_trouble': {
        'questions': ['house_january_rent', 'house_rent_rise'],
        'events': ['The Rent Is Late', 'The Rent Increase Letter'],
    },
    'buying_a_home': {
        'questions': ['house_buy_vs_rent', 'house_mortgage', 'house_twenty_percent', 'house_buying_costs',
                      'house_mortgage_total', 'house_equity'],
        'events': ['Buying Your First Home', 'Buying a Home Together', 'The Mortgage Is Declined'],
    },
    'buying_off_plan': {
        'questions': ['house_off_plan'],
        'events': ['The Off-Plan Apartment', 'Still a Hole in the Ground'],
    },
    'running_a_home': {
        'questions': ['house_upkeep', 'house_service_charge', 'house_running_costs'],
        'events': ['The Broken Boiler'],
    },
    'letting_out': {
        'questions': ['house_let_out', 'tax_rental_income'],
        'events': ['Renting Out the Spare Room', "The Lodger's Band"],
    },
    'repossession': {
        'questions': ['house_repossession'],
        'events': ['The Car Loan Letter', 'The Tow Truck at 6am'],
    },

    # --- Life & money -------------------------------------------------------------------------------
    'fake_payments': {
        'questions': ['scam_wrong_send', 'scam_fake_payment_msg'],
        'events': ['The Overpayment'],
    },
    'pins_and_codes': {
        'questions': ['scam_pin_call', 'scam_otp', 'bank_pin_private', 'bank_two_step', 'credit_id_safety',
                      'tax_id_private', 'bank_daily_limit'],
        'events': ['The Suspicious Texts', 'The Sim Swap Scam'],
    },
    'fake_jobs': {
        'questions': ['scam_job_fee'],
        'events': ['The Job Scam'],
    },
    'ponzi_and_pyramids': {
        'questions': ['scam_guaranteed_returns', 'scam_pyramid', 'scam_crypto_doubler', 'scam_too_good'],
        'events': ['The Pyramid Scheme Opportunity', 'The Buy-Back Scheme'],
    },
    'gurus_and_betting': {
        'questions': ['scam_trading_mentor', 'scam_sure_bets', 'mind_gamblers_fallacy'],
        'events': ['The Sure Odds Tipster', 'The Free Bet Text', 'Chasing Losses'],
    },
    'sim_swap': {
        'questions': ['scam_sim_swap'],
        'events': ['The Sim Swap Scam'],
    },
    'fake_lenders': {
        'questions': ['scam_loan_upfront', 'credit_licensed_lender'],
        'events': ['The Loan With a Fee First', 'Just One More Fee'],
    },
    'phishing': {
        'questions': ['scam_link_blocked', 'scam_public_wifi'],
        'events': ['Your Parcel Is Held'],
    },
    'romance_scams': {
        'questions': ['scam_romance'],
        'events': ['The Perfect Match Abroad', 'Customs Is Holding My Gold'],
    },
    'property_scams': {
        'questions': ['scam_cheap_property', 'house_land_search', 'house_hold_deposit'],
        'events': ['The Fake Landlord', 'The Chama Plot Deal'],
    },
    'too_cheap_to_be_true': {
        'questions': ['scam_prize_fee', 'scam_cheap_phone'],
        'events': ['Too Good to Be True'],
    },
    'urgent_impersonation': {
        'questions': ['scam_urgent_relative', 'scam_hacked_friend', 'scam_common_sign'],
        'events': ["Hi, It's Me, New Number"],
    },
    'when_money_goes_wrong': {
        'questions': ['scam_after_falling', 'bank_wrong_account'],
        'events': ['Sent to the Wrong Number', 'The Sim Swap Scam'],
    },
    'check_the_licence': {
        'questions': ['scam_check_licence'],
        'events': ['The Instagram Money Manager', 'The App Paying 20%'],
    },
    'why_insurance': {
        'questions': ['ins_purpose', 'ins_premium', 'ins_pooling', 'ins_expected_loss', 'ins_not_insurance', 'ins_small_losses'],
        'events': ['Insurance Cold Call', 'Renters Insurance'],
    },
    'health_cover': {
        'questions': ['ins_health_young', 'ins_no_cover_bill', 'ins_waiting_period', 'ins_copay', 'fam_parent_hospital'],
        'events': ['The Screaming Tooth', 'Medical Cover for the Family'],
    },
    'car_insurance': {
        'questions': ['ins_third_party', 'ins_excess', 'ins_higher_excess'],
        'events': ['The Insurance Renewal', 'The Accident'],
    },
    'life_and_funeral_cover': {
        'questions': ['ins_life_who', 'ins_term_life', 'ins_funeral'],
        'events': ['Life Insurance', 'The Funeral Contribution'],
    },
    'reading_the_policy': {
        'questions': ['ins_exclusions', 'ins_compare', 'ins_lying', 'ins_complaint'],
        'events': ['The Claim Is Rejected'],
    },
    'insuring_your_stuff': {
        'questions': ['ins_renters', 'ins_business_stock', 'ins_phone_premiums'],
        'events': ['Renters Insurance', 'The Break-In', 'The Car Theft'],
    },
    'holiday_expectations': {
        'questions': ['fam_christmas_family', 'mind_gift_pressure'],
        'events': ['The Gift Arms Race', 'The Group Holiday Spreadsheet'],
    },
    'couples_and_money': {
        'questions': ['fam_couple_talk', 'fam_yours_mine_ours', 'fam_split_by_income', 'fam_hidden_debt'],
        'events': ['The Money Talk', 'The Joint Account', 'Hidden Debt Revealed'],
    },
    'weddings_and_opportunity_cost': {
        'questions': ['fam_wedding_tradeoff', 'fam_ceremony_costs', 'plan_opportunity_cost'],
        'events': ['Planning the Wedding', 'The Ring Budget', 'The Wedding Loan Offer'],
    },
    'children': {
        'questions': ['fam_child_costs', 'fam_child_fund', 'fam_teach_kids', 'fam_one_income'],
        'events': ['Baby on the Way', 'The Education Fund'],
    },
    'money_stress': {
        'questions': ['fam_stress_decisions', 'mind_scarcity', 'mind_ostrich'],
        'events': ['The 3am Money Spiral'],
    },
    'financial_abuse': {
        'questions': ['fam_financial_abuse'],
        'events': ['Holding Your Bank Card', 'Asking Permission to Spend'],
    },
    'wills_and_beneficiaries': {
        'questions': ['fam_beneficiary', 'plan_will', 'plan_documents'],
        'events': ["A Will, Now You're a Parent"],
    },
}
