import streamlit as st
import networkx as nx
import pandas as pd
import plotly.graph_objects as go
import random
import itertools
from streamlit_plotly_events import plotly_events
import numpy as np

# ==========================================
# 1. DATA & GRAPH ENGINE
# ==========================================
@st.cache_data
def generate_population(num_people=100):
    first_names = ["Alice", "Bob", "Charlie", "David", "Eve", "Frank", "Grace", "Heidi", "Ivan", "Judy", "Kevin", "Liam", "Mia", "Noah", "Olivia"]
    last_names = ["Smith", "Tan", "Lee", "Chen", "Wong", "Ng", "Gomez", "Kim", "Patel"]
    unique_names = [f"{f} {l}" for f, l in itertools.product(first_names, last_names)][:num_people]

    universities = ["SUTD", "SIT", "NUS", "NTU", "SMU", "None"]
    majors = ["Design", "Computer Science", "Software Engineering", "Mechanical Engineering", "Business"]
    companies = ["Shopee", "Google", "Meta", "GovTech", "Grab", "Startup", "Unemployed"]

    # 1. Generate the random population
    pop = {name: {
        "Age": random.randint(19, 35),
        "University": random.choice(universities),
        "Major": random.choice(majors),
        "Company": random.choice(companies)
    } for name in unique_names}

    # 2. Inject the deterministic test cases into the population
    if "Alice Smith" in pop:
        pop["Alice Smith"] = {"Age": 23, "University": "SUTD", "Major": "Design", "Company": "Shopee", "Skills": {"Python", "UI/UX"}}
        
    if "Bob Tan" in pop:
        pop["Bob Tan"] = {"Age": 24, "University": "NUS", "Major": "Business", "Company": "Shopee"}
        
    if "Charlie Lee" in pop:
        pop["Charlie Lee"] = {"Age": 23, "University": "NTU", "Major": "Design", "Company": "Grab"}
        
    if "David Chen" in pop:
        pop["David Chen"] = {"Age": 22, "University": "SUTD", "Major": "Design", "Company": "Meta"}
        
    if "Eve Wong" in pop:
        pop["Eve Wong"] = {"Age": 23, "University": "SUTD", "Major": "Design", "Company": "Shopee"}
        
    if "Frank Ng" in pop:
        pop["Frank Ng"] = {"Age": 25, "University": "NTU", "Major": "Computer Science", "Company": "Meta"}
        
    if "Grace Gomez" in pop:
        pop["Grace Gomez"] = {"Age": 26, "University": "NUS", "Major": "Business", "Company": "Meta"}
        
    if "Heidi Kim" in pop:
        pop["Heidi Kim"] = {"Age": 21, "University": "SUTD", "Major": "Computer Science", "Company": "GovTech"}
        
    if "Ivan Patel" in pop:
        pop["Ivan Patel"] = {"Age": 24, "University": "NTU", "Major": "Computer Science", "Company": "Grab"}
        
    if "Judy Smith" in pop:
        pop["Judy Smith"] = {"Age": 28, "University": "SIT", "Major": "Mechanical Engineering", "Company": "GovTech"}
        
    if "Kevin Tan" in pop:
        pop["Kevin Tan"] = {"Age": 22, "University": "NUS", "Major": "Computer Science", "Company": "Startup"}
        
    if "Liam Lee" in pop:
        pop["Liam Lee"] = {"Age": 23, "University": "SMU", "Major": "Computer Science", "Company": "Startup"}

    return pop

@st.cache_resource
def build_social_graph(population):
    G = nx.Graph()
    for person, attrs in population.items():
        G.add_node(person, **attrs)

    nodes = list(G.nodes())
    for i in range(len(nodes)):
        for j in range(i + 1, len(nodes)):
            p1, p2 = nodes[i], nodes[j]
            p1_a, p2_a = population[p1], population[p2]
            
            # Start at 0.0, max possible is 1.0
            weight = 0.0
            links = []

            if p1_a["University"] == p2_a["University"] and p1_a["University"] != "None":
                weight += 0.3
                links.append(f"Uni ({p1_a['University']})")
            if p1_a["Major"] == p2_a["Major"]:
                weight += 0.2
                links.append(f"Major ({p1_a['Major']})")
            if p1_a["Company"] == p2_a["Company"] and p1_a["Company"] not in ["Unemployed", "Startup"]:
                weight += 0.5
                links.append(f"Work ({p1_a['Company']})")

            # Minimum threshold to form a connection is 0.5
            if weight >= 0.5:
                G.add_edge(p1, p2, weight=round(weight, 2), linked_by=", ".join(links))
    return G

def get_recommendations(G, user, katz_scores, top_n=5):
    """Recommends friends based on the cumulative multiplicative strength of all mutual friend paths."""
    if user not in G:
        return []
        
    direct_friends = set(G.neighbors(user))
    recommendations = {}
    
    for friend in direct_friends:
        for fof in G.neighbors(friend):
            if fof != user and fof not in direct_friends:
                if fof not in recommendations:
                    recommendations[fof] = {
                        "mutual_friends": [], 
                        "network_proximity": 0.0, # Replaced theoretical weight with true path score
                        "katz": katz_scores[fof]
                    }
                
                # Calculate the strength of this specific bridge (User ➔ Mutual ➔ FOF)
                bridge_strength = G[user][friend]['weight'] * G[friend][fof]['weight']
                
                # Add the mutual friend to the list, and add the bridge strength to the total score
                recommendations[fof]["mutual_friends"].append(friend)
                recommendations[fof]["network_proximity"] += bridge_strength
                
    # Sort by: 1. Network Proximity Score, 2. Katz Score as tie-breaker
    sorted_recs = sorted(
        recommendations.items(), 
        key=lambda x: (x[1]["network_proximity"], x[1]["katz"]), 
        reverse=True
    )
    
    return sorted_recs[:top_n]

# ==========================================
# 2. 3D VISUALIZATION
# ==========================================
def get_network_fig(G, highlight_node=None):
    pos = nx.spring_layout(G, dim=3, seed=42, k=0.5)

    edge_x, edge_y, edge_z = [], [], []
    for edge in G.edges():
        x0, y0, z0 = pos[edge[0]]
        x1, y1, z1 = pos[edge[1]]
        edge_x.extend([x0, x1, None])
        edge_y.extend([y0, y1, None])
        edge_z.extend([z0, z1, None])

    edge_trace = go.Scatter3d(
        x=edge_x, y=edge_y, z=edge_z,
        line=dict(width=1, color='#888'),
        hoverinfo='none', mode='lines', showlegend=False
    )

    node_x, node_y, node_z, node_color, node_size, node_names = [], [], [], [], [], []

    for node in G.nodes():
        x, y, z = pos[node]
        node_x.append(x)
        node_y.append(y)
        node_z.append(z)
        node_names.append(node)

        if highlight_node and node == highlight_node:
            node_color.append('red')
            node_size.append(12)
        elif highlight_node and node in G.neighbors(highlight_node):
            node_color.append('orange')
            node_size.append(8)
        else:
            node_color.append('lightblue')
            node_size.append(5)

    node_trace = go.Scatter3d(
        x=node_x, y=node_y, z=node_z,
        mode='markers', hoverinfo='text', text=node_names,
        marker=dict(color=node_color, size=node_size, opacity=0.9, line=dict(width=1, color='black'))
    )

    fig = go.Figure(data=[edge_trace, node_trace])
    fig.update_layout(
        height=700, margin=dict(l=0, r=0, b=0, t=0),
        scene=dict(xaxis=dict(visible=False), yaxis=dict(visible=False), zaxis=dict(visible=False)),
        uirevision='constant'
    )
    return fig, node_names

# ==========================================
# 3. MAIN UI
# ==========================================
st.set_page_config(layout="wide", page_title="Networking Simulator")

if 'selected_user' not in st.session_state:
    st.session_state.selected_user = "Alice Smith"

population = generate_population(100)
social_graph = build_social_graph(population)

# --- DYNAMIC KATZ CENTRALITY FIX ---
# 1. Get the adjacency matrix and calculate its eigenvalues
A = nx.adjacency_matrix(social_graph, weight='weight')
eigenvalues = np.linalg.eigvals(A.toarray())
max_eigenvalue = max(eigenvalues.real)

# 2. Set alpha to be strictly less than 1 / max_eigenvalue (we use 0.9 as a safety buffer)
safe_alpha = (1.0 / max_eigenvalue) * 0.9 if max_eigenvalue > 0 else 0.1

# 3. Calculate Katz using the safe alpha
katz_scores = nx.katz_centrality_numpy(social_graph, alpha=safe_alpha, weight='weight')

col1, col2 = st.columns([3, 1])

with col1:
    st.subheader(f"3D Interactive Connection Map: {st.session_state.selected_user}")

    fig, node_names_list = get_network_fig(social_graph, st.session_state.selected_user)
    selected_points = plotly_events(fig, click_event=True, hover_event=False, override_height=700)

    if selected_points:
        point_index = selected_points[0]['pointNumber']
        if point_index < len(node_names_list):
            clicked_name = node_names_list[point_index]
            if clicked_name != st.session_state.selected_user:
                st.session_state.selected_user = clicked_name
                st.rerun()

with col2:
    st.subheader("Profile Details")
    user = st.session_state.selected_user
    data = population[user]

    st.markdown(f"**Name:** {user}")
    st.markdown(f"**Age:** {data['Age']}")
    st.markdown(f"**University:** {data['University']}")
    st.markdown(f"**Major:** {data['Major']}")
    st.markdown(f"**Company:** {data['Company']}")
    st.markdown(f"**🌟 Influence Score:** `{katz_scores[user]:.4f}`")

    st.divider()
    all_keys = list(population.keys())
    new_selection = st.selectbox("Search/Select Individual:", options=all_keys,
                                 index=all_keys.index(user) if user in all_keys else 0)
    if new_selection != st.session_state.selected_user:
        st.session_state.selected_user = new_selection
        st.rerun()
        
    # --- FRIEND RECOMMENDATIONS WITH MUTUAL DROPDOWN ---
    st.divider()
    st.markdown("### 🤝 Suggested Friends")
    st.caption(f"People You May Know (for {user})")
    
    recommendations = get_recommendations(social_graph, user, katz_scores, top_n=5)
    
    if recommendations:
        for rank, (name, metrics) in enumerate(recommendations, 1):
            st.write(f"**{rank}. {name}**")
            
            # Show the new Network Proximity Score formatted to 4 decimal places
            st.caption(f"↳ Network Proximity Score: `{metrics['network_proximity']:.4f}`")
            
            # Create an expandable dropdown for the mutual friends
            mutual_list = metrics['mutual_friends']
            mutual_count = len(mutual_list)
            
            dropdown_label = f"👥 {mutual_count} Mutual Friend{'s' if mutual_count > 1 else ''}"
            
            with st.expander(dropdown_label):
                for mf in mutual_list:
                    st.write(f"- {mf}")
    else:
        st.info("No new recommendations available at this time.")

    # --- TOP INFLUENCERS ---
    st.divider()
    st.markdown("### 🏆 Global Top 5 Influencers")
    st.caption("Ranked by Katz Centrality")
    top_5 = sorted(katz_scores.items(), key=lambda x: x[1], reverse=True)[:5]
    for rank, (name, score) in enumerate(top_5, 1):
        st.write(f"**{rank}.** {name} *(Score: {score:.4f})*")

# ==========================================
# 4. CONNECTION TABLE (FULL PATH TRACKING)
# ==========================================
st.divider()
st.subheader(f"🔗 Detailed Connection Pathway for {st.session_state.selected_user}")

try:
    lengths = nx.single_source_shortest_path_length(social_graph, st.session_state.selected_user)
    paths = nx.single_source_shortest_path(social_graph, st.session_state.selected_user)

    table_data = []
    for target, degree in lengths.items():
        if degree == 0: continue

        full_path = paths[target]
        path_elements = []
        for i, person in enumerate(full_path[1:], start=1):
            suffix = "st" if i == 1 else "nd" if i == 2 else "rd" if i == 3 else "th"
            path_elements.append(f"{person} ({i}{suffix})")

        connection_chain = " ➔ ".join(path_elements)

        if degree == 1:
            edge_info = social_graph.get_edge_data(st.session_state.selected_user, target)
            reason = edge_info['linked_by']
            weight_val = edge_info['weight']
            weight_display = f"{weight_val:.2f}"
        else:
            reason = "Indirect Connection"
            # --- NEW: MULTIPLICATIVE PATH STRENGTH ---
            # Start at 1.0 (100%) and multiply the probability across each edge
            path_strength = 1.0
            for i in range(len(full_path) - 1):
                node_a = full_path[i]
                node_b = full_path[i+1]
                path_strength *= social_graph[node_a][node_b]['weight']
            
            weight_val = path_strength
            # Show up to 3 decimals to clearly see the decay
            weight_display = f"{weight_val:.3f} (Decayed)" 

        table_data.append({
            "Target Individual": target,
            "Degree": f"{degree}°",
            "Full Connection Pathway": connection_chain,
            "Shared Traits (1st Degree)": reason,
            "Strength": weight_display,
            "sort_weight": weight_val # Keep the raw float for accurate sorting
        })

    df_conn = pd.DataFrame(table_data)
    
    # Sort by Degree (closest first), then by decayed mathematical strength (highest first)
    df_conn['deg_int'] = df_conn['Degree'].str.extract(r'(\d+)').astype(int)
    df_conn = df_conn.sort_values(by=["deg_int", "sort_weight"], ascending=[True, False]).drop(columns=['deg_int', 'sort_weight'])

    st.dataframe(df_conn, width='stretch', hide_index=True)

except Exception as e:
    st.info("No connections found for this individual.")