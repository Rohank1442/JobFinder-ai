import React from 'react';

// Define the shape of your Job data for TypeScript
interface Job {
  id: number;
  title: string;
  company: string;
  location: string;
  experience: string;
  salary: string;
  apply_link: string;
  role: string;
}

async function getJobs(): Promise<Job[]> {
  // Using the absolute URL for the FastAPI backend
  const res = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/api/jobs`, {
  cache: 'no-store',
});

  if (!res.ok) {
    throw new Error('Failed to fetch jobs from backend');
  }

  return res.json();
}

export default async function JobsPage() {
  const jobs = await getJobs();

  // Grouping logic
  const grouped = jobs.reduce((acc: Record<string, Job[]>, job) => {
    const exp = (job.experience || '').toLowerCase();

    let key = 'Other';
    if (exp.includes('intern')) key = 'Internships';
    else if (exp.includes('junior') || exp.includes('fresher') || exp.includes('0-') || exp.includes('1-')) key = 'Entry Level / Junior';
    else if (exp.includes('senior') || /5\+|7\+|10\+/.test(exp)) key = 'Senior Level';

    if (!acc[key]) acc[key] = [];
    acc[key].push(job);
    return acc;
  }, {});

  return (
    <main className="min-h-screen bg-gray-50 p-8">
      <div className="max-w-5xl mx-auto">
        <header className="mb-10">
          <h1 className="text-4xl font-extrabold text-gray-900">Get wellfound jobs according to your role without going through every job</h1>
          <p className="text-gray-500 mt-2">Showing {jobs.length} jobs found on wellfound</p>
        </header>

        {Object.entries(grouped).length === 0 && (
          <div className="text-center p-20 bg-white rounded-2xl border shadow-sm">
            <p className="text-gray-500">No jobs found in the database. Run your scraper first!</p>
          </div>
        )}

        {Object.entries(grouped).map(([section, sectionJobs]) => (
          <section key={section} className="mb-12">
            <h2 className="text-2xl font-bold text-gray-800 mb-6 border-b pb-2">
              {section} <span className="text-sm font-normal text-gray-400 ml-2">({sectionJobs.length})</span>
            </h2>

            <div className="grid gap-6 md:grid-cols-2">
              {sectionJobs.map((job) => (
                <a
                  key={job.id}
                  href={job.apply_link}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="group block bg-white border border-gray-200 rounded-2xl p-6 shadow-sm hover:shadow-md hover:border-blue-300 transition-all"
                >
                  <div className="flex justify-between items-start">
                    <div>
                      <h3 className="font-bold text-xl text-gray-900 group-hover:text-blue-600 transition-colors">
                        {job.title}
                      </h3>
                      <p className="text-blue-600 font-medium">{job.company}</p>
                    </div>
                  </div>
                  
                  <div className="mt-4 flex flex-wrap gap-2">
                    <span className="bg-gray-100 text-gray-700 px-3 py-1 rounded-full text-xs font-medium">
                      📍 {job.location}
                    </span>
                    <span className="bg-green-50 text-green-700 px-3 py-1 rounded-full text-xs font-medium">
                      💰 {job.salary}
                    </span>
                  </div>

                  <p className="text-sm text-gray-500 mt-4 italic">
                    Requires: {job.experience}
                  </p>
                </a>
              ))}
            </div>
          </section>
        ))}
      </div>
    </main>
  );
}