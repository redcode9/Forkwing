// An issue owns its article numbers and publication decisions.
function required(value) {
  const clean = value.trim();
  if (!clean) {
    throw new TypeError("Required field is empty");
  }
  return clean;
}

export function issue(title) {
  return {
    title: required(title),
    articles: [],
    nextNumber: 1,
  };
}

export function submit(issue, title, author, section, body) {
  const article = {
    number: issue.nextNumber,
    title: required(title),
    author: required(author),
    section: required(section),
    body: required(body),
    approved: false,
  };
  issue.articles.push(article);
  issue.nextNumber += 1;
  return article;
}

export function lookup(issue, number) {
  return issue.articles.find(article => article.number === number) ?? null;
}

export function approve(article) {
  article.approved = true;
}

export function edit(article, body) {
  article.body = required(body);
  article.approved = false;
}

export function ready(issue) {
  return issue.articles.filter(article => article.approved);
}

export function drafts(issue) {
  return issue.articles.filter(article => !article.approved);
}

export function withdraw(issue, number) {
  const index = issue.articles.findIndex(item => item.number === number);
  if (index < 0) return null;
  return issue.articles.splice(index, 1)[0];
}

export function retitle(article, title) {
  article.title = required(title);
  article.approved = false;
}
