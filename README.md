# TSA-Software-Development-26-27

Team Number: 1086-5

## Project Overview:
Our project’s goal is to improve the way students learn by simulating a one-on-one tutoring experience that provides personalized and interactive guidance. Through our app RECALL, students will be able to upload their own learning materials, which will then be organized into lessons taught by an AI virtual teacher. The concepts will be explained using visual examples, diagrams, and verbal narration. Our application enables students to even interrupt the virtual teacher at any point to ask questions and clarify confusion before the lesson moves forward. We will also be implementing an adaptive learning system that evaluates students’ responses, recognizes gaps in their understanding, and alters the approach accordingly. Additionally, the application will track students’ progress, identify periods of inactivity, and have an optional camera detection to then notify the learner when necessary.

Another key novel feature of our application is the ability to hold students accountable and ensure they truly gain the knowledge. Existing AI learning tools, such as ChatGPT, only generate output without checking if the student is actually reading or understanding the material. RECALL solves this by tracking students’ progress, identifying periods of inactivity, and using pop quizzes along with camera detection (using computer vision techniques) to notify learners if they are gazing away for too long or falling asleep.

Essentially, the goal of RECALL is to simulate a real life, human teacher that a student can access at any time. RECALL ultimately aims to improve passive studying methods and adapt to each student’s individual learning needs, emphasizing thorough understanding of the material.

## How RECALL Works / Key Features:
* Document Upload: Students upload their own educational materials, like PDFs.
* Content Processing: RECALL extracts and organizes the information from the uploaded material. It then compiles it all into a lesson format.
* Instruction: The AI Tutor presents the concepts throguh a digital whiteboard, where it draws/writes in real time. This whiteboard feature even accomodates for diagrams, equations, key definitions, etc. The tutor also narrates and teaches the concept through speech.
* Real-time Interaction: Students can interrupt lessons, ask questions, and request clarification on any concept.
* Attention awareness: We utilize a computer vision model to monitor the student's engagement with the lesson using their camera (subject to user consent and privacy safeguards).
* Knowledge assesment: Since a core goal of our app is to ensure that information truly sticks with the user after the lesson, we use quizzes and questions to evaluate the student's understanding of the material.
* Progress Tracking: Students can monitor their learning process and view relevant stats to identify concepts that need additional review.
