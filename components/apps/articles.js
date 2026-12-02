import React, { useState } from 'react';
import { PROJECTS } from './projects-data';

const ARTICLES = [
    {
        id: "kubernetes-basics-101",
        title: "Kubernetes Basics 101",
        date: "29 March 2026",
        summary: "What Kubernetes is, the architecture, core objects, networking, config and secrets, storage, monitoring, and real-world patterns - from scratch.",
        tags: ["Kubernetes", "Fundamentals"],
        url: "https://the-illiterates.readthedocs.io/en/latest/01-kubernetes-basics-101/",
    },
    {
        id: "docker-introduction",
        title: "Docker Introduction",
        date: "25 April 2026",
        summary: "Building and running containers, Dockerfile anatomy, and Docker Compose - the fundamentals behind every container-based project since.",
        tags: ["Docker", "Fundamentals"],
        url: "https://the-illiterates.readthedocs.io/en/latest/02-docker-introduction/",
    },
    {
        id: "secure-aks-platform",
        title: "Building a Secure AKS Platform",
        date: "14 November 2026",
        summary: "A hardened image, Terraform-built Azure foundation, workload identity with no password anywhere, zero-trust NetworkPolicy, Kyverno guardrails, and a vulnerability loop - every control applied to a real, running AKS cluster and verified live.",
        tags: ["Azure", "Kubernetes", "DevSecOps", "Terraform"],
        url: "https://the-illiterates.readthedocs.io/en/latest/03-secure-aks-platform/",
    },
];

// Every project's README, published as a page by tools/readme-site. Opened in dark to match the desktop.
const WRITEUPS = PROJECTS.filter((p) => p.read).map((p) => ({
    id: `project-${p.id}`,
    title: p.title,
    date: p.date,
    summary: p.summary,
    tags: (p.domains || []).slice(0, 4),
    url: `${p.read}?theme=dark`,
}));

function Card({ post, onOpen }) {
    return (
        <div
            tabIndex={0}
            onClick={() => onOpen(post)}
            onKeyDown={(e) => { if (e.key === "Enter") onOpen(post); }}
            className="m-2 p-3 w-72 flex items-start rounded border border-white border-opacity-10 hover:bg-white hover:bg-opacity-10 focus:bg-fd-blue focus:bg-opacity-40 outline-none cursor-pointer"
        >
            <img className="w-12 h-12 flex-shrink-0" src="./themes/Adwaita/apps/articles.svg" alt="" />
            <div className="ml-3 min-w-0">
                <div className="text-sm font-bold leading-tight">{post.title}</div>
                <div className="text-xs text-fdt-cyan mt-1">{post.date}</div>
                <div className="text-xs text-gray-400 mt-1">{post.summary}</div>
                <div className="flex flex-wrap gap-1 mt-2">
                    {post.tags.map((tag) => (
                        <span key={tag} className="text-[10px] px-1.5 py-0.5 rounded bg-fd-blue bg-opacity-30 text-fdt-cyan">
                            {tag}
                        </span>
                    ))}
                </div>
            </div>
        </div>
    );
}

export function Articles() {
    const [open, setOpen] = useState(null);

    if (open) {
        return (
            <div className="w-full h-full flex flex-col bg-fd-cool-grey text-white select-none">
                <div className="flex items-center justify-between px-3 py-1.5 bg-fd-window-title border-b border-black border-opacity-40 text-sm">
                    <button onClick={() => setOpen(null)} className="px-2 py-0.5 rounded hover:bg-white hover:bg-opacity-10 outline-none">
                        &larr; Back
                    </button>
                    <span className="truncate mx-2 font-medium">{open.title}</span>
                    <a href={open.url} target="_blank" rel="noreferrer" className="px-2 py-0.5 rounded hover:bg-white hover:bg-opacity-10 whitespace-nowrap">
                        Open in new tab
                    </a>
                </div>
                <iframe className="flex-grow w-full bg-white" src={open.url} title={open.title} frameBorder="0"></iframe>
            </div>
        );
    }

    return (
        <div className="w-full h-full flex flex-col bg-fd-cool-grey text-white select-none overflow-y-auto windowMainScreen">
            <div className="px-5 pt-4 pb-2 text-lg font-medium">Articles</div>
            <div className="px-5 pb-3 text-xs text-gray-400">
                From <a href="https://the-illiterates.readthedocs.io/" target="_blank" rel="noreferrer" className="text-fdt-cyan hover:underline">The Illiterates</a>, my learning journal. Click one to read it.
            </div>
            <div className="flex flex-wrap justify-start px-3">
                {ARTICLES.map((post) => <Card key={post.id} post={post} onOpen={setOpen} />)}
            </div>
            <div className="px-5 pt-5 pb-2 text-lg font-medium">Project write-ups</div>
            <div className="px-5 pb-3 text-xs text-gray-400">
                The README of each project on GitHub, as a page to read. {WRITEUPS.length} write-ups, newest first.
            </div>
            <div className="flex flex-wrap justify-start px-3 pb-4">
                {WRITEUPS.map((post) => <Card key={post.id} post={post} onOpen={setOpen} />)}
            </div>
        </div>
    );
}

export default Articles;

export const displayArticles = () => {
    return <Articles />;
}
