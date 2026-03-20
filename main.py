import streamlit as st
import networkx as nx
import pandas as pd
import plotly.graph_objects as go
import random
import itertools
from streamlit_plotly_events import plotly_events  # Requires: pip install streamlit-plotly-events


# ==========================================
# 1. DATA & GRAPH ENGINE
# ==========================================
@st.cache_data
def generate_population(num_people=100):
    first_names = ["Alice", "Bob", "Charlie", "David", "Eve", "Frank", "Grace", "Heidi", "Ivan", "Judy", "Kevin",
                   "Liam", "Mia", "Noah", "Olivia"]
    last_names = ["Smith", "Tan", "Lee", "Chen", "Wong", "Ng", "Gomez", "Kim", "Patel"]
    unique_names = [f"{f} {l}" for f, l in itertools.product(first_names, last_names)][:num_people]

    universities = ["SUTD", "SIT", "NUS", "NTU", "SMU", "None"]
    majors = ["Design", "Computer Science", "Software Engineering", "Mechanical Engineering", "Business"]
    companies = ["Shopee", "Google", "Meta", "GovTech", "Grab", "Startup", "Unemployed"]

    pop = {name: {
        "Age": random.randint(19, 35),
        "University": random.choice(universities),
        "Major": random.choice(majors),
        "Company": random.choice(companies)
    } for name in unique_names}

    # Manual override for Alice Smith as per requirements
    if "Alice Smith" in pop:
        pop["Alice Smith"] = {"Age": 23, "University": "SUTD", "Major": "Design", "Company": "Shopee"}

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
            weight, links = 0, []

            if p1_a["University"] == p2_a["University"] and p1_a["University"] != "None":
                weight += 3;
                links.append(f"Uni ({p1_a['University']})")
            if p1_a["Major"] == p2_a["Major"]:
                weight += 2;
                links.append(f"Major ({p1_a['Major']})")
            if p1_a["Company"] == p2_a["Company"] and p1_a["Company"] not in ["Unemployed", "Startup"]:
                weight += 4;
                links.append(f"Work ({p1_a['Company']})")

            if weight >= 4:
                G.add_edge(p1, p2, weight=weight, linked_by=", ".join(links))
    return G


# ==========================================
# 2. 3D VISUALIZATION
# ==========================================
def get_network_fig(G, highlight_node=None):
    pos = nx.spring_layout(G, dim=3, seed=42, k=0.5)

    # Trace 0: Edges
    edge_x, edge_y, edge_z = [], [], []
    for edge in G.edges():
        x0, y0, z0 = pos[edge[0]];
        x1, y1, z1 = pos[edge[1]]
        edge_x.extend([x0, x1, None]);
        edge_y.extend([y0, y1, None]);
        edge_z.extend([z0, z1, None])

    edge_trace = go.Scatter3d(
        x=edge_x, y=edge_y, z=edge_z,
        line=dict(width=1, color='#888'),
        hoverinfo='none', mode='lines', showlegend=False
    )

    # Trace 1: Nodes
    node_x, node_y, node_z, node_color, node_size, node_names = [], [], [], [], [], []

    for node in G.nodes():
        x, y, z = pos[node]
        node_x.append(x);
        node_y.append(y);
        node_z.append(z);
        node_names.append(node)

        if highlight_node and node == highlight_node:
            node_color.append('red');
            node_size.append(12)
        elif highlight_node and node in G.neighbors(highlight_node):
            node_color.append('orange');
            node_size.append(8)
        else:
            node_color.append('lightblue');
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

col1, col2 = st.columns([3, 1])

with col1:
    # ADDED: Title above the plotly graph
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

    st.divider()
    all_keys = list(population.keys())
    new_selection = st.selectbox("Search/Select Individual:", options=all_keys,
                                 index=all_keys.index(user) if user in all_keys else 0)
    if new_selection != st.session_state.selected_user:
        st.session_state.selected_user = new_selection
        st.rerun()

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

        edge_info = social_graph.get_edge_data(st.session_state.selected_user, target) if degree == 1 else None
        reason = edge_info['linked_by'] if edge_info else "Indirect Connection"
        weight = str(edge_info['weight']) if edge_info else "N/A"

        table_data.append({
            "Target Individual": target,
            "Degree": f"{degree}°",
            "Full Connection Pathway": connection_chain,
            "Shared Traits (1st Degree)": reason,
            "Strength": weight
        })

    df_conn = pd.DataFrame(table_data)
    df_conn['deg_int'] = df_conn['Degree'].str.extract('(\d+)').astype(int)
    df_conn = df_conn.sort_values("deg_int").drop(columns=['deg_int'])

    st.dataframe(df_conn, width='stretch', hide_index=True)

except Exception as e:
    st.info("No connections found for this individual.")