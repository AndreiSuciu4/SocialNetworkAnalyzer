# SocialNetworkAnalyzer  

A web application that models and analyzes a **Twitter-like social network** using the **Neo4j graph database** for storing and exploring data.  
The project was developed as part of a Master’s dissertation and demonstrates the applicability of **Social Network Analysis (SNA)** techniques for detecting communities, identifying influential users, and generating personalized recommendations.  

---

## Features  

- User authentication and registration (with hashed passwords).  
- Publish, delete, and retweet posts.  
- Automatic tweet generation using **Google Generative AI**.  
- Recommendation system:  
  - Relevant tweets (based on PageRank & retweet count).  
  - Influential users (local & global) using PageRank, Closeness, and Betweenness Centrality.  
  - Trending hashtags.  
- Search for users and posts.  
- Interactive community graph visualization (**Cytoscape.js**).  
- Profile pages with posts, retweets, followers, and following lists.  

--- 

### Tech Stack  
- **Python 3**  
- **Flask** – Web server & REST API.  
- **Neo4j + Neo4j Python Driver** – Graph database.  
- **PyJWT, bcrypt** – Authentication & security.  
- **APScheduler** – Scheduled jobs (update communities & centrality scores).  
- **Cytoscape.js** – Community graph visualization.  
- **Google Generative AI (genai)** – Content generation.  

---

## Network Analysis  

Implemented algorithms and metrics:  

- **Community Detection**: Louvain, Leiden.  
- **Centrality Measures**: PageRank, Betweenness, Closeness.  
- **Recommendations**

---

## Screenshots  

### Home  
Feed with posts, tweet composer, recommendations.  
![Home Screenshot](images/home_page.png)  

### Explore  
Search users and posts.  
![Explore Screenshot](images/explore_page.png)  

### Communities  
Interactive community graph visualization.  
![Communities Screenshot](images/community_page.png)  

### Profile  
User profile with posts and retweets.  
![Profile Screenshot](images/profile_page.png)  

---

## Future Work  

- Expand dataset with real large-scale data.  
- Test the recommendation system with real users.  
- Integrate advanced algorithms & machine learning techniques.  
- Develop the platform into a scalable product.  
---
