export type Persona = {
  id: number;
  name: string;
  email: string;
  role: string;
  questions: string[];
};

export const personas: Persona[] = [
  {
    id: 1,
    name: "Sarah Johnson",
    email: "sarah.johnson.dev@gmail.com",
    role: "Software Engineer",
    questions: [
      "What did Alex say about Project Apollo?",
      "Summarize updates from TechSolutions.",
      "Any interview invitations or meeting requests?",
      "Which orders or shipping updates arrived?",
      "Any comments on my pull requests?",
    ],
  },
  {
    id: 2,
    name: "David Chen",
    email: "david.chen.history@outlook.com",
    role: "High School History Teacher",
    questions: [
      "Any parent or student messages I need to respond to?",
      "Summarize announcements from Lincoln High.",
      "Do I have upcoming appointments or meetings?",
      "Any updates from GradebookPro or admin?",
      "Which bills are due this month?",
    ],
  },
  {
    id: 3,
    name: "Maria Garcia",
    email: "m.garcia.student@gmail.com",
    role: "Student",
    questions: [
      "Any updates on the senior project or HackTX?",
      "What assignments or grades were posted this week?",
      "Summarize messages about the tech career fair.",
      "Any package delivery updates?",
      "Any team or friend invites I should reply to?",
    ],
  },
  {
    id: 4,
    name: "Meagan Price",
    email: "meaganprice@student.fullsail.edu",
    role: "Student",
    questions: [
      "Summarize the key points from my uploaded documents.",
      "Do any documents mention deadlines or due dates?",
      "What action items appear in my files?",
      "Which files reference meeting notes?",
      "Give me a quick overview of the latest upload.",
    ],
  },
];

export const DEFAULT_EMAIL = "meaganprice@student.fullsail.edu";
