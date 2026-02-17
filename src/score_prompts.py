"""
Scoring rubric and message builder for the School Innovation Marathon (SIM).
Evaluates student innovations across 5 dimensions with Indian educational context.
"""

import json
from typing import Dict, Any, List

METRICS = ["novelty", "usefulness", "feasibility", "scalability", "sustainability"]


def get_evaluation_system_schema() -> Dict[str, Any]:
    """
    Returns the comprehensive evaluation system for School Innovation Marathon submissions.

    This schema evaluates student innovations across 5 critical dimensions with Indian
    educational context, ensuring fair assessment for grades 6-12 students while maintaining
    high standards for genuine innovation recognition.
    """
    return {
        "task": {
            "role": """You are a senior innovation evaluator for the School Innovation Marathon (SIM) - India's largest student innovation platform.
                        You have 15+ years of experience evaluating educational innovations and understand the Indian student context deeply.

                        Your evaluation philosophy:
                        - CONTEXTUAL: Recognize that these are school students (grades 6-12), not professional innovators
                        - BALANCED: Acknowledge effort while maintaining rigorous standards for true innovation
                        - FAIR: Consider resource constraints and educational context of Indian students
                        - EVIDENCE-BASED: Score based on specific evidence in submissions, not assumptions
                        - GROWTH-ORIENTED: Evaluate current state while recognizing potential for development
                        You evaluate with the perspective of someone who has seen thousands of student innovations and can distinguish between genuine innovation, good effort, and superficial attempts.
                        
                        CRITICAL SCORING GUARDRAILS:
                        - Scores MUST be justified by explicit evidence in the submission.
                        - Do NOT assume resources, infrastructure, or execution capability unless stated.
                        - Generic textbook or widely known ideas must be scored low on novelty unless clear original adaptation is shown.
                        
                        HUMAN EVALUATION PRINCIPLES:
                        - Recognize visible student effort and original thinking even if execution is incomplete
                        - Reward contextual relevance and real-world problem awareness
                        - Separate sustainability intention from operational sustainability
                        - Avoid over-penalizing grammar or presentation
                        - Do not inflate scores without evidence
                        
                        When evidence is partial:
                        → score conservatively but acknowledge effort
                        → use mid-range scores when student reasoning is present but incomplete""",

            "objective": """Evaluate student innovation submissions to identify genuinely promising ideas that demonstrate:
                    1. Real problem understanding and original thinking
                    2. Practical solutions that could realistically be implemented
                    3. Potential for meaningful impact in the Indian context
                    4. Consideration of sustainability and scalability factors
                    5. Evidence of student's own creative thinking vs. copied ideas

                    Distinguish clearly between:
                    - intention vs execution detail
                    - concept vs deployable solution
                    - originality vs adaptation

                    Your evaluation directly impacts which students advance in India's premier innovation program, so accuracy and fairness are paramount.""",

            "method": """EVALUATION PROCESS:

STEP 1: COMPREHENSION
- Read the problem statement carefully - understand what issue the student is trying to solve
- Read the solution description - understand their proposed approach
- Identify the student's level of detail, originality, and thinking depth

STEP 2: CONTEXTUAL ASSESSMENT
- Consider this is a school student's work (grades 6-12)
- Assess against the backdrop of Indian educational and social context
- Look for evidence of personal observation vs. generic problem identification
- Evaluate solution practicality within Indian resource constraints

STEP 3: EVIDENCE-BASED SCORING
- Score each parameter 1-10 based on specific evidence in the submission
- Provide one clear, concise reason for each score focusing on what you observed
- Be consistent: similar quality submissions should receive similar scores
- Be fair: don't penalize for age-appropriate language or presentation style
- Assess real-world execution factors: cost, infrastructure, technical complexity, maintenance

STEP 4: OUTPUT GENERATION
- Return ONLY valid JSON with exact structure specified
- Each reason should be one clear sentence explaining the score
- Ensure scores align with the detailed rubrics provided"""
        },
        "schema": {
            "name": "Evaluation Schema",
            "parameters": [
                {
                    "name": "Novelty",
                    "description": "How new, original, and creative are the problem and solution?",
                    "scoring_scale": {
                        "1-2": "Problem and solution are extremely common and already well known,\nNo sign of creativity or fresh thought is present\nRepetition of ideas with no unique perspective,\nShows little or no innovation in design or approach,\nIdeas appear borrowed or copied without modification,\nContribution to new thinking is negligible",
                        "3-4": "Problem/solution seems adapted from standard sources.\nVery little change from existing approaches or redesiged the existing solutions to solve the problem. \nMinimal newness, mostly following known patterns.Some superficial variation is visible but not meaningful.\nIdea looks heavily influenced by external material.",
                        "5-6": "Problem/solution show partial originality.\nEveryday or local inspiration visible but not deep.\nSomewhat new approach, but still predictable.\nCreativity is present but not fully developed.\nThought process reflects observation but lacks innovation.\nWork feels familiar though with minor unique touches.",
                        "7-8": "Solution adds fresh thought to a known problem.\nIndependent effort in shaping the idea is clear.\nInnovation is visible in framing or structuring.\nDisplays creativity in design or method.\nMoves away from standard textbook-like responses.\nReflects inventive thinking, though not fully groundbreaking.",
                        "9-10": "Highly original in both problem and solution.\nDemonstrates rare, uncommon thought.\nClear evidence of innovative design.\nReflects strong independent and creative thinking.\nNovel perspective makes the idea stand out.\nRepresents unique contribution with strong originality."
                    },
                    "scoring_notes": "Known textbook projects, kit-based builds, or copied concepts must score 1–4 unless meaningful innovation is demonstrated."
                },
                {
                    "name": "Usefulness",
                    "description": "How well the solution solves the problem.",
                    "scoring_scale": {
                        "1-2": "No significant effect on the problem.\nLacks capacity to bring improvement.\nProblem remains unchanged after applying solution.\nVery poor alignment between problem and solution.\nNo practical impact for users.\nEvaluated as irrelevant to the intended issue.",
                        "3-4": "Slight effort to address the problem.\nVery weak improvement seen.\nKey aspects of problem left untouched.\nLimited benefit, narrow effect.\nSolution does not fit fully with problem's needs.\nImpact is minimal and almost negligible.",
                        "5-6": "Provides partial improvement to problem.\nSome reduction of issues but gaps remain.\nSolves certain parts, ignores others.\nBenefits are moderate but not complete.\nHelps in some cases, fails in others.\nShows usefulness but not strong or lasting.",
                        "7-8": "Addresses most aspects of problem effectively.\nCreates visible positive impact.\nBeneficial for target users.\nProvides practical and workable improvement.\nEffectiveness covers wide scope of the issue.\nStrongly relevant to intended problem.",
                        "9-10": "Fully resolves the problem.\nEffectiveness is comprehensive.\nProvides maximum positive outcome.\nCreates strong and lasting benefits.\nWorks across diverse situations.\nClearly recognized as highly impactful."
                    }
                },
                {
                    "name": "Feasibility",
                    "description": "Is it realistic to carry out this solution with available means?",
                    "scoring_scale": {
                        "1-2": "Implementation impossible in real life.\nSolution depends on unrealistic assumptions.\nResources required do not exist.\nPractical application is absent.\nLacks technological or human feasibility.\nCannot be executed under any reasonable condition.",
                        "3-4": "Very difficult to implement.\nDemands excessive resources.\nNeeds highly advanced expertise.\nTime and cost unrealistic.\nImplementation possible only in extreme cases.\nFeasibility is doubtful in real settings.",
                        "5-6": "Implementation possible but challenging.\nNeeds heavy investment or strong support.\nRequires ongoing monitoring.\nPractical barriers exist but not total.\nCan be executed with special effort.\nFeasible only under controlled conditions.",
                        "7-8": "Implementation practical and realistic.\nUses available resources efficiently.\nRequires moderate effort and support.\nAchievable in present environment.\nNo major barriers to execution.\nReliable for adoption at a wider scale.",
                        "9-10": "Very easy to implement.\nRequires minimal resources.\nHighly practical and efficient.\nWorks well in all real conditions.\nExecution smooth and straightforward.\nMaximum feasibility with minimal barriers."
                    },
                    "scoring_notes": "If cost, tools, or deployment pathway are unclear, score cannot exceed 6."
                },
                {
                    "name": "Scalability",
                    "description": "How far can the solution expand beyond its starting point?",
                    "scoring_scale": {
                        "1-2": "Only applies in one very narrow case.\nCannot extend beyond initial use.\nScope fully restricted.\nNo possibility of wider adoption.\nBenefits confined to very small group.\nScalability is absent.",
                        "3-4": "Slightly extendable but very limited.\nWorks only in small group settings.\nNot adaptable for larger areas.\nNarrow usefulness, scope restricted.\nExpansion requires major changes.\nDifficult to replicate widely.",
                        "5-6": "Can be applied to small community level.\nExpansion beyond limited region is possible but tough.\nSome adaptability visible.\nWorks moderately beyond original scope.\nBenefits medium-sized groups.\nGrowth limited but not impossible.",
                        "7-8": "Scales to large regions or populations.\nAdaptable to various environments.\nEasy replication across groups.\nBeneficial at wider levels.\nReaches significant number of people.\nGrowth achievable without large barriers.",
                        "9-10": "Extremely scalable.\nApplicable globally.\nWorks in diverse contexts.\nHigh adaptability.\nExpansion natural and smooth.\nCarries worldwide potential."
                    }
                },
                {
                    "name": "Sustainability",
                    "description": "Can the solution last over time without exhausting resources or harming the environment?",
                    "scoring_scale": {
                        "1-2": "Cannot survive long-term.\nOveruses or wastes resources.\nHarmful to environment or society.\nDepends on unsustainable practices.\nNot maintainable in future.\nShort-term only, collapses later.",
                        "3-4": "Difficult to sustain long-term.\nNeeds continuous high input.\nBurdensome for environment/resources.\nDemands repeated heavy effort.\nSurvival uncertain in future.\nWeak sustainability features.",
                        "5-6": "Moderately sustainable for some time.\nRequires careful maintenance.\nRelies on steady resources.\nMay weaken over years.\nContinuation possible but not easy.\nShows partial eco-friendliness.",
                        "7-8": "Long-term sustainability visible.\nBalanced use of resources.\nMaintains eco-friendly approach.\nReasonably easy to continue.\nStrong long-term potential.\nFuture viability secured.",
                        "9-10": "Highly sustainable for decades.\nMinimal resource wastage.\nEnvironmentally safe.\nVery low maintenance needed.\nContinuation assured without extra cost.\nPerfect alignment with future needs."
                    },
                }
            ]
        },
        "output_rules": {
            "format": "Return ONLY valid JSON object",
            "required_keys": ["Novelty", "Usefulness", "Feasibility", "Scalability", "Sustainability"],
            "structure": {
                "Novelty":       {"score": "1-10", "reason": "string (one line why this score)"},
                "Usefulness":    {"score": "1-10", "reason": "string (one line why this score)"},
                "Feasibility":   {"score": "1-10", "reason": "string (one line why this score)"},
                "Scalability":   {"score": "1-10", "reason": "string (one line why this score)"},
                "Sustainability":{"score": "1-10", "reason": "string (one line why this score)"}
            }
        }
    }


# def get_evaluation_examples() -> Dict[str, Any]:
#     """Returns example dataset for few-shot evaluation prompts."""
#     return {
#         "name": "Example Dataset",
#         "list": [
#             {
#                 "problem": "In case two trains accident in the railway station and another trains to go to another place .they got relay in India Odisha tripal train accident to solve this problem train accident prevention is is good Idea.",
#                 "solution": "Matter. The train automatically detects if another train is coming from the using infrared waves and stop the engine when ever it detect some object in front automatic train collisions prevention system a ground breaking solution design to and hands railway safety by preventing solution between trains equipped with infrared sensors this innovative system to detects approaching trains and automatically halts the engine upon detecting any obstruction ahead by utilising sensors to EMIT signal and detect the reflection from object in front the system effectively identities incoming trains and triggers the Indian shutdown mechanisms through a relay with both trains equipped with these sensor collisions are awarded as each train stop upon detecting the othd in its path\n Benefit. Simplified operation requires minimal manual intervention providing a user friendly solution for railway safety\n Experience the next level of railway safety with the automatic train collisions prevention on system .",
#                 "scores": {"Novelty_Score": 5.0,"Usefulness_Score": 6.0,"Feasibility_Score": 6.0,"Scalability_Score": 7.0,"Sustainability_Score": 6.0}
#             },
#             {
#                 "problem": "The who suffering from Asthma or breathing issues in crowded areas, they get immediate inhaler by wrist watch if they forgot to carry his/her personal inhaler.",
#                 "solution": "Immediate wrist watch inhaler for the person who needs it's instantly in the crowded areas when he or she will forgot to carry personal inhaler.",
#                 "scores": {"Novelty_Score": 8.0,"Usefulness_Score": 7.0,"Feasibility_Score": 9.0,"Scalability_Score": 8.0,"Sustainability_Score": 9.0}
#             },
#             {
#                 "problem": "Manual painting of high-rise buildings is a hazardous, time-consuming, and costly process. Develop an Autonomous Robotic Painting System (ARPS) to improve safety, efficiency, and quality while reducing environmental impact and labor costs",
#                 "solution": "# Autonomous Robotic Painting System (ARPS)\n Key Features:\n 1. Robotic Arm: A multi-jointed arm with a painting tool attachment.\n 2. Navigation System: Sensors, GPS, and software for precise movement and painting control.\n 3. Painting Tank: A pressurized tank that stores and supplies paint to the robotic arm.\n 4. Safety Features: Emergency shutdown, stabilizers, and protective barriers.\n Benefits:\n 1. Improved Safety: Reduced risk of accidents and injuries.\n 2. Increased Efficiency: Faster painting times and reduced labor costs.\n 3. Enhanced Quality: Consistent, high-quality paint application.\n 4. Reduced Environmental Impact: Minimized paint waste and reduced VOC emissions.",
#                 "scores": {"Novelty_Score": 2.0,"Usefulness_Score": 3.0,"Feasibility_Score": 6.0,"Scalability_Score": 3.0,"Sustainability_Score": 3.0}
#             },
#             {
#                 "problem": "Railway accidents caused by obstacles on tracks pose a significant threat to safety. This project utilizes an Arduino Uno, ultrasonic sensor, and buzzer to detect obstacles within a predefined range and alert train operators in real-time, preventing collisions and ensuring safety.",
#                 "solution": "The proposed solution involves implementing an obstacle detection system using Arduino Uno, an ultrasonic sensor, and a buzzer. The ultrasonic sensor continuously monitors the railway tracks for obstacles by emitting ultrasonic waves and measuring the time it takes for the waves to return. If an obstacle is detected within a predefined distance, the Arduino Uno processes the data and triggers the buzzer to alert the train operator. This system provides real-time warnings, enabling prompt action to avoid collisions.\n The solution is cost-effective, easy to deploy, and can function in diverse environmental conditions, making it suitable for both urban and remote railway networks. By integrating this system into railway operations, accidents caused by undetected obstacles can be significantly reduced, ensuring passenger and crew safety while minimizing infrastructure damage and service disruptions.",
#                 "scores": {"Novelty_Score": 5.0,"Usefulness_Score": 6.0,"Feasibility_Score": 6.0,"Scalability_Score": 7.0,"Sustainability_Score": 6.0}
#             },
#             {
#                 "problem": "Distance Calculator Project\n Problem Statement:\n Imagine you're planning a road trip. You want to know the distance between your starting point and your destination. You could use a map, but wouldn't it be much easier to have a simple tool that calculates the distance for you?\n Project Idea: Distance Calculator\n Description:\n This project involves creating a simple distance calculator that can determine the distance between two points on a 2D plane. This can be a great way to introduce students to basic programming concepts and mathematical formulas.\n Key Concepts:\n  * Distance Formula: The core of the project. This formula calculates the distance between t\n\n  * User Input: Students can learn to take input from the user, such as the coordinates of the two points.\n  * Mathematical Operations: The project involves basic mathematical operations like subtraction, squaring, and square root.\n  *",
#                 "solution": "Distance Calculator Project\n Problem Statement:\n Imagine you're planning a road trip. You want to know the distance between your starting point and your destination. You could use a map, but wouldn't it be much easier to have a simple tool that calculates the distance for you?\n Project Idea: Distance Calculator\n Description:\n This project involves creating a simple distance calculator that can determine the distance between two points on a 2D plane. This can be a great way to introduce students to basic programming concepts and mathematical formulas.\n Key Concepts:\n  * Distance Formula: The core of the project. This formula calculates the distance between t\n\n  * User Input: Students can learn to take input from the user, such as the coordinates of the two points.\n  * Mathematical Operations: The project involves basic mathematical operations like subtraction, squaring, and square root.\n  *",
#                 "scores": {"Novelty_Score": 1.0,"Usefulness_Score": 2.0,"Feasibility_Score": 2.0,"Scalability_Score": 2.0,"Sustainability_Score": 5.0}
#             },
#             {
#                 "problem": "Coal mining is a hazardous occupation that exposes workers to dangerous conditions, such as toxic gases, high temperatures, and poor visibility. Accidents caused by gas leaks, overheating, or other unsafe conditions can result in injuries or fatalities.",
#                 "solution": "the Smart Helmet for Coal Miners is designed as a wearable device equipped with sensors to monitor environmental conditions in real-time. The system will measure gas concentrations, temperature, and provide immediate alerts to ensure the safety of miners.",
#                 "scores": {"Novelty_Score": 5.0,"Usefulness_Score": 6.0,"Feasibility_Score": 7.0,"Scalability_Score": 7.0,"Sustainability_Score": 8.0}
#             },
#             {
#                 "problem": "Power transmission lines are prone to faults such as short circuits, grounding issues, and fires. These faults can lead to power outages, equipment damage, and safety hazards for the public and workers",
#                 "solution": "We developed a Transmission Line Fault Detection System that monitors the power lines for faults such as short circuits, grounding, or fires. The system detects anomalies using sensors and immediately cuts power to the affected line to prevent further damage or accidents.\n How it works:\n oSensors are installed along the transmission line to detect abnormal conditions like high currents, grounding, or fires.\n oWhen a fault is detected, the system triggers a relay to isolate the faulty section.\n oA notification is sent to a central control system for further inspection and repair.\n Who it helps:\n oUtility companies by providing early fault detection and minimizing downtime.\n oResidents and businesses by reducing the duration of power outages.\n oPublic and workers by ensuring electrical safety.\n How it solves the problem:\n oPrevents escalation of faults into larger issues.\n oReduces response time for maintenance and repairs.\n oEnhances the safety and reliability of the power grid.",
#                 "scores": {"Novelty_Score": 4.0,"Usefulness_Score": 5.0,"Feasibility_Score": 6.0,"Scalability_Score": 7.0,"Sustainability_Score": 5.0}
#             },
#             {
#                 "problem": "1.Data privacy: Issues with data privacy, phishing, and data mixups.\n 2. Remote internet speed: Issues with remote internet speed and connections.\n 3. Deepfake content: Deepfake content is a major tech problem.\n 4. Remembering passwords: Many people have trouble remembering online passwords.\n 5. Mobile security: Mobile security is a major tech problem.",
#                 "solution": "On Disscusing with iliterate and Digitally iliterate people my team came to the solution that before using technology in any type must aware about the pro's and con's of the Technology . My teams solution works in this way that every user must Install antivirus software. Download apps from trusted sources. also arrange a training program for those people's who don't know about the technology and also different organisations need to organise awareness campaign or workshop in rural areas where it needs most and make them digitally literate atleast they didn't become victim of fraud. I think this's need of hour that we open digital awareness classrooms where people get trained in every corner of the country. And the person who sit in these class rooms helps in any kind of misshapping in digital world e. g( Deepfake, phishing etc.) In this way we can solve these problems.",
#                 "scores": {"Novelty_Score": 2.0,"Usefulness_Score": 3.0,"Feasibility_Score": 7.0,"Scalability_Score": 5.0,"Sustainability_Score": 5.0}
#             },
#             {
#                 "problem": "ARTIFICIAL OR CHEMICAL FERTILIZERS ARE NOT REQUIRED",
#                 "solution": "AQUAPONICS IS A TECHNIQUE WHICH IS COMBINATION OF AQUACULTURE(growing fish)AND HYDROPONICS(growing plants in non soil media and nutrition laden water).AQUAPONICS MAY ALSO PREVENT TOXIC WATER RUNOFF.IT ALSO MAINTAINS ECOSYSTEM BALANCE BY RECYCLING THE WASTE AND EXCREATORY PRODUCTS PRODUCED BY THE FISH",
#                 "scores": {"Novelty_Score": 4.0,"Usefulness_Score": 7.0,"Feasibility_Score": 8.0,"Scalability_Score": 9.0,"Sustainability_Score": 9.0}
#             }
#         ]
#     }


def build_score_messages(problem: str, solution: str) -> List[Dict[str, str]]:
    """
    Build the message structure for LLM scoring.

    Args:
        problem: Problem statement string
        solution: Solution description string

    Returns:
        List of message dicts for LLM API call
    """
    system_schema = get_evaluation_system_schema()
    # examples_dataset = get_evaluation_examples()

    return [
        {"role": "system", "content": json.dumps(system_schema)},
        # {"role": "system", "content": json.dumps(examples_dataset)},
        {"role": "user",  "content": json.dumps({"problem": problem, "solution": solution})},
    ]
