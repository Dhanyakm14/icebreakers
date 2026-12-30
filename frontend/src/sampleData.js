export const SAMPLE_REQUEST = 'Build a modern website quickly'

export const SAMPLE_ITEMS = [
  {
    id: 'deliverable',
    label: 'What to build',
    status: 'confirmed',
    value: 'A website',
    quote: 'website',
    question: null,
    readings: [],
  },
  {
    id: 'style',
    label: 'Style',
    status: 'unclear',
    value: null,
    quote: 'modern',
    question: 'What should "modern" look like?',
    readings: ['Clean and simple, with lots of space', 'Bold, with bright colours and animation'],
  },
  {
    id: 'deadline',
    label: 'Deadline',
    status: 'unclear',
    value: null,
    quote: 'quickly',
    question: 'What date do you need it by?',
    readings: ['Within one week', 'Within one month'],
  },
  {
    id: 'purpose',
    label: 'Purpose',
    status: 'missing',
    value: null,
    quote: null,
    question: 'What is the website for?',
    readings: ['To show information about a business', 'To sell products online'],
  },
  {
    id: 'budget',
    label: 'Budget',
    status: 'missing',
    value: null,
    quote: null,
    question: 'What is your budget?',
    readings: [],
  },
]