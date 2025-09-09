import {Component, OnDestroy, OnInit} from '@angular/core';
import cytoscape, { Core, ElementDefinition } from 'cytoscape';
import fcose from 'cytoscape-fcose';
import {UserGraph, UserMetrics} from '../../../model/user';
import {UserDetailsDialogComponent} from '../user-details-dialog/user-details-dialog.component';
import {UserService} from '../../../service/user.service';
import {MessageService} from 'primeng/api';
import {LoadingService} from '../../../service/loading.service';
import {HttpErrorResponse} from '@angular/common/http';

cytoscape.use(fcose as any);

@Component({
  selector: 'app-communities-content',
  standalone: true,
  templateUrl: './communities-content.component.html',
  imports: [
    UserDetailsDialogComponent
  ],
  styleUrls: ['./communities-content.component.css']
})
export class CommunitiesContentComponent implements OnInit, OnDestroy {
  private cy!: Core;
  dialogOpen = false;
  selectedUserMetrics!: UserMetrics;
  selectedUsername!: string;
  usersGraph!: UserGraph[];

  constructor(private userService: UserService,
              private messageService: MessageService,
              private loading: LoadingService) {
  }

  ngOnInit() {
    this.loadUsersGraph();
  }

  private loadUsersGraph(){
    this.loading.show();
    this.userService.getCommunityGraph().subscribe({
      next: (data) => {
        if (data) {
          this.usersGraph = data;
          const container = document.getElementById('cy')!;
          this.initGraph(container);
        }
        this.loading.hide();
      },
      error: (err: HttpErrorResponse) => {
        this.messageService.add({ severity: 'error', summary: err.message });
        this.loading.hide();
      }
    });
  }

  ngOnDestroy(): void {
    this.cy?.destroy();
  }

  private initGraph(container: HTMLElement) {
    const elements = this.toElements();

    if (this.cy) {
      this.cy.destroy();
    }

    this.setCyStyle(container, elements);

    const fcoseOpts = {
      name: 'fcose',
      quality: 'proof',
      randomize: true,
      nodeSeparation: 60,
      idealEdgeLength: 80,
      edgeElasticity: 0.2,
      nodeRepulsion: 4500,
      gravity: 0.25,
      animate: true,
      animationDuration: 600
    } as any;

    this.cy.layout(fcoseOpts).run();

    const refreshLOD = () => {
      const z = this.cy.zoom();
      this.cy.nodes().forEach(n => {
        const size = z < 0.7 ? '0px' : (n.hasClass('ego') ? '11px' : '9px');
        n.style('font-size', size);
      });
      this.cy.edges().forEach(e => { e.style({ 'font-size': z < 1.0 ? '0px' : '9px' }); });
    };
    this.cy.on('zoom', refreshLOD);
    this.cy.on('layoutstop', () => {
      this.cy.fit(undefined, 40);
      refreshLOD();
    });

    this.cy.on('tap', 'node', (evt) => {
      const node = evt.target;
      const d = node.data();
      if (!d.username) {
        return;
      }

      const hood = node.closedNeighborhood();
      this.cy.elements().difference(hood).addClass('faded');
      hood.removeClass('faded');
      this.cy.fit(hood, 60);

      this.selectedUsername = d.username ?? d.label ?? '';
      this.selectedUserMetrics = {
        communityId: d.communityId ?? d.metrics?.communityId ?? 0,
        pagerankScore: d.metrics?.pagerankScore ?? 0,
        betweennessScore: d.metrics?.betweennessScore ?? 0,
        closenessScore: d.metrics?.closenessScore ?? 0
      };
      this.dialogOpen = true;
    });

    this.cy.on('tap', (evt) => {
      if (evt.target === this.cy) {
        this.cy.elements().removeClass('faded');
        this.cy.fit(undefined, 40);
      }
    });
  }

  private setCyStyle(container: HTMLElement, elements: cytoscape.ElementDefinition[]) {
    this.cy = cytoscape({
      container,
      elements,
      style: [
        {
          selector: '.community',
          style: {
            'shape': 'round-rectangle',
            'background-opacity': 0.06,
            'background-color': '#3b82f6',
            'border-width': '1px',
            'border-color': '#e5e7eb',
            'padding': '18px',
            'label': 'data(label)',
            'font-size': '10px',
            'text-valign': 'top',
            'text-halign': 'center',
            'text-margin-y': -8,
            'z-compound-depth': 'bottom'
          }
        },
        {
          selector: 'node.member',
          style: {
            'width': '10px',
            'height': '10px',
            'background-color': 'data(color)',
            'label': 'data(label)',
            'font-size': '9px',
            'color': '#111827',
            'text-margin-y': -12,
            'text-halign': 'center',
            'text-wrap': 'wrap',
            'text-max-width': '90px',
            'opacity': 0.95
          }
        },
        {
          selector: 'node.ego',
          style: {
            'width': '16px',
            'height': '16px',
            'background-color': '#1d4ed8',
            'border-color': '#0ea5e9',
            'border-width': '3px',
            'label': 'data(label)',
            'font-size': '11px'
          }
        },
        {
          selector: 'edge',
          style: {
            'width': '1px',
            'line-color': '#cbd5e1',
            'curve-style': 'haystack',
            'opacity': 0.35,
            'label': 'data(label)',
            'font-size': '9px',
            'text-background-color': '#fff',
            'text-background-opacity': 1,
            'text-background-padding': '2px'
          }
        },
        {selector: '.faded', style: {'opacity': 0.15}}
      ],
      layout: {name: 'grid'}
    });
  }

  private toElements() {
    const elements: ElementDefinition[] = [];
    const palette = ['#60a5fa', '#34d399', '#fbbf24', '#f472b6', '#a78bfa', '#f87171', '#22d3ee', '#c084fc'];

    const counts = new Map<number, number>();
    for (const u of this.usersGraph)
      if (u.communityId != null) {
        counts.set(u.communityId, (counts.get(u.communityId) ?? 0) + 1);
      }

    const communities = Array.from(counts, ([communityId, size]) => ({
      communityId, label: `Community ${communityId}`, size
    }));

    const colorByCommunity = new Map<number, string>();
    communities.forEach((c, i) => colorByCommunity.set(c.communityId, palette[i % palette.length]));

    elements.push(...communities.map(c => ({
      data: {id: `c${c.communityId}`, label: c.label},
      classes: 'community'
    })));

    elements.push(...this.usersGraph.map(u => ({
      data: {
        id: u.id,
        username: u.username,
        communityId: u.communityId,
        metrics: u.metrics ?? null,
        parent: u.communityId != null ? `c${u.communityId}` : undefined,
        label: '',
        color: (u.communityId != null ? colorByCommunity.get(u.communityId)! : '#9ca3af')
      },
      classes: (u.isEgo ? 'ego ' : '') + 'member'
    })));

    for (const u of this.usersGraph) {
      for (const v of (u.neighborIds || [])) {
        elements.push({data: {source: u.id, target: v, label: ''}});
      }
    }

    return elements;
  }

  onDialogClosed() {
    this.dialogOpen = false;
    if (this.cy) {
      this.cy.elements().removeClass('faded');
      this.cy.fit(undefined, 40);
    }
  }

}


