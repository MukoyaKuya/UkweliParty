"""Public frequently asked questions page."""
from django.shortcuts import render


FAQS = [
    {
        "question": "Why the name Ukweli?",
        "answer": "Ukweli means truth in Kiswahili. The name reflects the party’s commitment to its ideals, its vision and the people of Kenya.",
    },
    {
        "question": "What does the party symbol represent?",
        "answer": "The sugarcane represents the potential for Kenya’s freedoms to grow when people work together to deepen them. Its sweetness reflects the open, free, accountable, equitable and prosperous society the party seeks.",
    },
    {
        "question": "When was Ukweli Party founded?",
        "answer": "Ukweli Party received full registration from the Office of the Registrar of Political Parties in January 2017.",
    },
    {
        "question": "Who founded Ukweli Party?",
        "answer": "The party was founded collectively by Kenyans with experience in social justice, human rights, democracy and public accountability.",
    },
    {
        "question": "Is Ukweli Party only for young people?",
        "answer": "No. The party welcomes Kenyans of all ages and backgrounds who share its vision and are ready to take an active part in building a just, equitable and inclusive country.",
    },
    {
        "question": "What does Ukweli Party stand for?",
        "answer": "The party works toward a better Kenya for everyone: public leadership grounded in service, an equitable and inclusive economy, access to essential social services, environmental justice, active citizenship, the rule of law and an end to impunity.",
    },
    {
        "question": "Is Ukweli Party part of a political coalition?",
        "answer": "The party’s published FAQ says it is not a member of a political coalition. It says any future alliance would need to be principled and based on shared ideals.",
    },
    {
        "question": "What are some of the party’s achievements?",
        "answer": "The party points to the experience and records of its members in influencing change, and to its work bringing their skills and commitment together in a broader movement.",
    },
    {
        "question": "Where is Ukweli Party based?",
        "answer": "Ukweli Party is a national party headquartered in Nairobi. Its published FAQ lists the Secretariat at Kenya House on Koinange Street and notes that the party also has county offices.",
    },
    {
        "question": "How do I join Ukweli Party?",
        "answer": "Use the membership registration page on this website to get started. You can also contact the party if you need help with registration.",
        "link_text": "Join the party",
        "link_url": "join",
    },
    {
        "question": "How can I take part in party activities?",
        "answer": "You can become a member, volunteer, help organize in your area, attend local meetings, recruit other supporters, contribute to campaigns or support party candidates.",
    },
    {
        "question": "What makes Ukweli Party different?",
        "answer": "Ukweli Party describes itself as a people’s movement that works beyond election periods. It rejects tribal mobilization, sexism, patronage, sectionalism and bigotry, and emphasizes integrity and accountability.",
    },
    {
        "question": "What does “Nguvu kwa Mwananchi” mean?",
        "answer": "“Power to the People” reflects Article 1 of Kenya’s Constitution, which places sovereign power with the people. The party says its purpose is to help restore that power to the people of Kenya.",
    },
    {
        "question": "Where can I find more information?",
        "answer": "Explore the pages on this website or contact the party team for more information.",
        "link_text": "Contact the party",
        "link_url": "contact",
    },
]


def faqs(request):
    return render(request, "core/faqs.html", {"faqs": FAQS})
