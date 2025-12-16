import jobs from '../public/jobs.json';

export default function Home() {
  const grouped = jobs.reduce((acc, job) => {
    const key = job.experience.toLowerCase().includes('intern')
      ? 'Intern'
      : job.experience.toLowerCase().includes('junior') || job.experience.includes('2+')
      ? 'Junior'
      : job.experience.toLowerCase().includes('senior') || job.experience.includes('5+')
      ? 'Senior'
      : 'Other';

    acc[key] = acc[key] || [];
    acc[key].push(job);
    return acc;
  }, {});

  return (
    <main className="p-8 max-w-5xl mx-auto">
      <h1 className="text-3xl font-bold mb-6">Job Listings</h1>

      {Object.entries(grouped).map(([section, jobs]) => (
        <section key={section} className="mb-10">
          <h2 className="text-2xl font-semibold mb-4">{section}</h2>

          <div className="grid gap-4">
            {jobs.map((job, idx) => (
              <a
                key={idx}
                href={job.apply_link}
                target="_blank"
                className="border rounded-xl p-4 hover:shadow"
              >
                <h3 className="font-semibold text-lg">{job.title}</h3>
                <p className="text-sm text-gray-600">{job.company} • {job.location}</p>
                <p className="text-sm mt-1">Experience: {job.experience}</p>
              </a>
            ))}
          </div>
        </section>
      ))}
    </main>
  );
}